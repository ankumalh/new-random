#!/usr/bin/env python3
"""Mint a fresh Adobe IMS access token via OAuth2 client_credentials.

This is a browser-free, cache-free token minter: every call performs a fresh
``client_credentials`` grant and returns the new token. Credentials are read
strictly from environment variables so the eval runner can refresh tokens
unattended:

  IMS_CLIENT_ID      (required)
  IMS_CLIENT_SECRET  (required)
  IMS_SCOPES         (optional; space/comma separated; defaults to DEFAULT_SCOPES)
  IMS_TOKEN_URL      (optional; defaults to the stage endpoint)

Run standalone to sanity-check minting:

  python3 refresh_ims_token.py              # prints a JSON summary
  python3 refresh_ims_token.py --stdout-token   # prints only the access token
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone


DEFAULT_TOKEN_URL = "https://ims-na1-stg1.adobelogin.com/ims/token/v3"

# Same scope set the Node refresh script uses (its normalizeScopeOrder preferred list).
DEFAULT_SCOPES = [
    "openid",
    "AdobeID",
    "aem.assets.delivery",
    "aem.assets.author",
    "aem.folders",
    "aem.experimental",
    "additional_info.projectedProductContext",
]


class TokenError(RuntimeError):
    """Raised when an IMS token cannot be minted."""


def resolve_scopes() -> str:
    raw = os.environ.get("IMS_SCOPES", "").strip()
    if not raw:
        return " ".join(DEFAULT_SCOPES)
    parts = [part for part in re.split(r"[,\s]+", raw) if part]
    return " ".join(parts) if parts else " ".join(DEFAULT_SCOPES)


def mint_token(timeout_s: float = 30.0) -> dict[str, object]:
    """Mint a brand-new IMS access token. Always hits IMS; never reads a cache."""

    client_id = os.environ.get("IMS_CLIENT_ID", "")
    client_secret = os.environ.get("IMS_CLIENT_SECRET", "")
    missing = [
        name
        for name, value in (("IMS_CLIENT_ID", client_id), ("IMS_CLIENT_SECRET", client_secret))
        if not value
    ]
    if missing:
        raise TokenError(f"Missing required environment variable(s): {', '.join(missing)}")

    token_url = os.environ.get("IMS_TOKEN_URL", DEFAULT_TOKEN_URL)
    scope = resolve_scopes()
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
        "token_type": data.get("token_type", "bearer"),
        "scope": scope,
    }


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stdout-token", action="store_true", help="Print only the access token")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv or sys.argv[1:])
    try:
        record = mint_token()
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
                    "token_type": record["token_type"],
                    "scope": record["scope"],
                },
                indent=2,
            )
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
