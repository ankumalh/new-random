#!/usr/bin/env python3
"""Mint or reuse an Adobe IMS access token via OAuth2 client_credentials.

This mirrors the AEM IMS helper used by the sysd tooling: prefer a fresh cache
file, otherwise read OAuth Server-to-Server credentials and scopes from the AEM
Developer Console workspace JSON, with environment variables as an override.

  IMS_CLIENT_ID / AEM_IMS_CLIENT_ID          (env fallback)
  IMS_CLIENT_SECRET / AEM_IMS_CLIENT_SECRET  (env fallback)
  IMS_SCOPES / AEM_IMS_SCOPES                (env scope override)
  IMS_TOKEN_URL / AEM_IMS_TOKEN_URL          (optional; defaults to stage)
  IMS_TOKEN_CACHE / AEM_IMS_TOKEN_CACHE      (optional token cache path)
  IMS_CONFIG / AEM_IMS_CONFIG                (optional console JSON path)

Run standalone to sanity-check minting:

  python3 refresh_ims_token.py              # prints a JSON summary
  python3 refresh_ims_token.py --stdout-token   # prints only the access token
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path


DEFAULT_TOKEN_URL = "https://ims-na1-stg1.adobelogin.com/ims/token/v3"
DEFAULT_CACHE = Path.home() / ".cache" / "aem-ims" / "e344380-ims-token.json"
DEFAULT_CONFIG = Path.home() / ".config" / "aem-ims" / "e344380-console.json"
DEFAULT_IMS_ORG_ID = "0E29196E66578EA50A494023@AdobeOrg"
DEFAULT_MIN_TTL_SECONDS = 600

PREFERRED_SCOPE_ORDER = [
    "openid",
    "AdobeID",
    "read_organizations",
    "aem.assets.delivery",
    "aem.assets.author",
    "aem.folders",
    "aem.experimental",
    "additional_info.projectedProductContext",
]


class TokenError(RuntimeError):
    """Raised when an IMS token cannot be minted."""


def split_scopes(value: object) -> list[str]:
    """Split comma/whitespace separated scopes while preserving order."""
    if isinstance(value, list):
        scopes = []
        for item in value:
            scopes.extend(split_scopes(item))
        return scopes
    return [part for part in re.split(r"[,\s]+", str(value or "")) if part]


def normalize_scope_order(scopes: list[str]) -> list[str]:
    """Match the Node helper's stable scope ordering."""
    seen = set()
    ordered = []
    for scope in [*PREFERRED_SCOPE_ORDER, *scopes]:
        if scope in scopes and scope not in seen:
            seen.add(scope)
            ordered.append(scope)
    return ordered


def _env(name: str) -> str:
    return os.environ.get(name, "").strip()


def _first_env(*names: str) -> str:
    for name in names:
        value = _env(name)
        if value:
            return value
    return ""


def _decode_token_scopes(access_token: str) -> list[str]:
    try:
        payload = access_token.split(".")[1]
        payload += "=" * (-len(payload) % 4)
        claims = json.loads(base64.urlsafe_b64decode(payload))
    except (IndexError, ValueError, json.JSONDecodeError):
        return []
    raw_scopes = claims.get("scope") or claims.get("scp") or claims.get("scopes")
    return split_scopes(raw_scopes)


def _expires_at(expires_in: int) -> str:
    return (
        datetime.now(timezone.utc) + timedelta(seconds=max(expires_in - 30, 0))
    ).isoformat()


def read_cached_token(
    path: Path | None = None,
    min_ttl_seconds: int = DEFAULT_MIN_TTL_SECONDS,
) -> dict[str, object] | None:
    """Return cached token JSON when it has enough lifetime left."""
    cache_path = path or resolve_cache_path()
    try:
        data = json.loads(cache_path.read_text(encoding="utf-8"))
        access_token = data.get("access_token")
        expires_at = data.get("expires_at")
        if not isinstance(access_token, str) or not isinstance(expires_at, str):
            return None
        expiry = datetime.fromisoformat(expires_at.replace("Z", "+00:00"))
        ttl_seconds = int((expiry - datetime.now(timezone.utc)).total_seconds())
        if ttl_seconds <= min_ttl_seconds:
            return None
        data["expires_in"] = ttl_seconds
        data.setdefault("scope", " ".join(_decode_token_scopes(access_token)))
        return data
    except (OSError, ValueError, json.JSONDecodeError):
        return None


def load_console_credential(path: Path | None = None) -> dict[str, object]:
    """Load OAuth Server-to-Server credential details from console JSON."""
    config_path = path or resolve_config_path()
    try:
        cfg = json.loads(config_path.read_text(encoding="utf-8"))
    except OSError as error:
        raise TokenError(f"Missing config at {config_path}") from error

    credentials = (
        cfg.get("project", {})
        .get("workspace", {})
        .get("details", {})
        .get("credentials", [])
    )
    oauth = None
    for credential in credentials:
        oauth = credential.get("oauth_server_to_server")
        if oauth:
            break
    if not oauth:
        raise TokenError(f"No oauth_server_to_server credential found in {config_path}")

    secrets = oauth.get("client_secrets") or []
    if isinstance(secrets, list):
        client_secret = next((value for value in secrets if isinstance(value, str)), "")
    else:
        client_secret = next(
            (value for value in secrets.values() if isinstance(value, str)),
            "",
        )

    return {
        "client_id": oauth.get("client_id", ""),
        "client_secret": client_secret,
        "scopes": split_scopes(oauth.get("scopes", [])),
        "ims_org_id": cfg.get("project", {})
        .get("org", {})
        .get("ims_org_id", DEFAULT_IMS_ORG_ID),
    }


def load_credential() -> dict[str, object]:
    """Load credentials from env first, then AEM Developer Console config."""
    client_id = _first_env("IMS_CLIENT_ID", "AEM_IMS_CLIENT_ID")
    client_secret = _first_env("IMS_CLIENT_SECRET", "AEM_IMS_CLIENT_SECRET")
    raw_scopes = _first_env("IMS_SCOPES", "AEM_IMS_SCOPES")
    if client_id and client_secret and raw_scopes:
        return {
            "client_id": client_id,
            "client_secret": client_secret,
            "scopes": split_scopes(raw_scopes),
            "ims_org_id": _first_env("IMS_ORG", "AEM_IMS_ORG_ID") or DEFAULT_IMS_ORG_ID,
        }

    try:
        credential = load_console_credential()
    except TokenError:
        if not client_id or not client_secret:
            raise
        credential = {
            "client_id": client_id,
            "client_secret": client_secret,
            "scopes": PREFERRED_SCOPE_ORDER,
            "ims_org_id": _first_env("IMS_ORG", "AEM_IMS_ORG_ID") or DEFAULT_IMS_ORG_ID,
        }

    if client_id:
        credential["client_id"] = client_id
    if client_secret:
        credential["client_secret"] = client_secret
    if raw_scopes:
        credential["scopes"] = split_scopes(raw_scopes)
    if _first_env("IMS_ORG", "AEM_IMS_ORG_ID"):
        credential["ims_org_id"] = _first_env("IMS_ORG", "AEM_IMS_ORG_ID")
    return credential


def resolve_cache_path() -> Path:
    raw = _first_env("IMS_TOKEN_CACHE", "AEM_IMS_TOKEN_CACHE")
    return Path(raw).expanduser() if raw else DEFAULT_CACHE


def resolve_config_path() -> Path:
    raw = _first_env("IMS_CONFIG", "AEM_IMS_CONFIG")
    return Path(raw).expanduser() if raw else DEFAULT_CONFIG


def resolve_token_url() -> str:
    return _first_env("IMS_TOKEN_URL", "AEM_IMS_TOKEN_URL") or DEFAULT_TOKEN_URL


def resolve_scopes() -> str:
    credential = load_credential()
    return " ".join(normalize_scope_order(split_scopes(credential.get("scopes", []))))


def mint_token(timeout_s: float = 30.0, force: bool = False) -> dict[str, object]:
    """Return a cached token when fresh, otherwise mint one for this process."""
    if not force:
        cached = read_cached_token()
        if cached:
            return cached

    credential = load_credential()
    client_id = str(credential.get("client_id") or "")
    client_secret = str(credential.get("client_secret") or "")
    missing = [
        name
        for name, value in (("IMS_CLIENT_ID", client_id), ("IMS_CLIENT_SECRET", client_secret))
        if not value
    ]
    if missing:
        raise TokenError(f"Missing required environment variable(s): {', '.join(missing)}")

    token_url = resolve_token_url()
    scopes = normalize_scope_order(split_scopes(credential.get("scopes", [])))
    scope = " ".join(scopes)
    body = urllib.parse.urlencode(
        {
            "grant_type": "client_credentials",
            "client_id": client_id,
            "client_secret": client_secret,
            "scope": scope,
        }
    ).encode("utf-8")

    request = urllib.request.Request(
        token_url,
        data=body,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout_s) as response:
            data = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace")[:500]
        raise TokenError(f"IMS token request failed: HTTP {error.code} {detail}") from error
    except urllib.error.URLError as error:
        raise TokenError(f"IMS token request failed: {error}") from error

    token = data.get("access_token")
    if not token:
        raise TokenError(f"IMS response missing access_token: {json.dumps(data)[:300]}")

    return {
        "access_token": token,
        "expires_in": int(data.get("expires_in", 0)),
        "expires_at": _expires_at(int(data.get("expires_in", 0))),
        "token_type": data.get("token_type", "bearer"),
        "scope": scope,
        "scopes": scopes,
        "token_url": token_url,
    }


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--force", action="store_true", help="Mint a new token even if cache is fresh")
    parser.add_argument("--stdout-token", action="store_true", help="Print only the access token")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv or sys.argv[1:])
    try:
        record = mint_token(force=args.force)
    except TokenError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1

    if args.stdout_token:
        print(record["access_token"])
    else:
        print(
            json.dumps(
                {
                    "refreshed_at": datetime.now(timezone.utc).isoformat(),
                    "expires_in": record["expires_in"],
                    "expires_at": record.get("expires_at"),
                    "token_type": record["token_type"],
                    "scope": record.get("scope") or " ".join(record.get("scopes", [])),
                },
                indent=2,
            )
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
