#!/usr/bin/env python3
"""
Download dispatcher validation log from Cloud Manager for web-tier pipeline codeQuality step.

CM returns a small JSON envelope containing `{"redirect": "<Azure blob SAS URL>"}`
for the dispatcher validation log. Fetch the redirect via a second `api_request`
(service=cm_logs) call and read the log content from the envelope body — never
write the envelope itself to disk as if it were the log.

Usage:
    from download_dispatcher_validation_log import run as download_dispatcher_validation_log
    result = download_dispatcher_validation_log(
        api_request, program_id, pipeline_id, execution_id, phase_id, step_id,
    )

Returns:
    {"success": True, "files": {"dispatcher_log": "/workspace/.logs/dispatcher_validation.log"},
     "log_size_bytes": <int>, "log_lines": <int>}
    or
    {"success": False, "error": "<reason>"}
"""

import json
import re
import sys
from pathlib import Path
from typing import Any, Callable, Dict, Optional


def _parse_envelope(raw: Any) -> Optional[Dict[str, Any]]:
    """Return the platform_tools api_request envelope as a dict, or None if unparseable."""
    if isinstance(raw, dict):
        return raw
    if isinstance(raw, (bytes, bytearray)):
        try:
            raw = bytes(raw).decode("utf-8")
        except UnicodeDecodeError:
            return None
    if isinstance(raw, str) and raw.strip():
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            return None
        if isinstance(parsed, dict):
            return parsed
    return None


def _extract_redirect(body: Any) -> Optional[str]:
    """CM returns {"redirect": "<url>"} in the api_request envelope's body. Only accept
    the documented key so that a stray URL-shaped field (e.g. a self-link) can't be
    mistaken for the log location."""
    if isinstance(body, dict):
        v = body.get("redirect")
        if isinstance(v, str) and (v.startswith("https://") or v.startswith("http://")):
            return v
    if isinstance(body, str):
        try:
            parsed = json.loads(body)
        except json.JSONDecodeError:
            return None
        if isinstance(parsed, dict):
            return _extract_redirect(parsed)
    return None


def _redact(text: str) -> str:
    """Strip Azure SAS query params so error messages don't leak an active token.

    Redacts: sig (signature — the actual credential), se (expiry), st (start),
    sv (service version), sp (permissions), spr (protocol), sr/srt (resource kind),
    ss (service). Leaking any of these narrows what an attacker with a captured
    URL would need to guess.
    """
    if not isinstance(text, str):
        return text
    return re.sub(r"([?&])(sig|se|st|sv|sp|spr|sr|srt|ss)=[^&\s\"']+", r"\1\2=REDACTED", text)


def _http_status(env: Dict[str, Any]) -> Optional[int]:
    """Coerce status_code to int — some sandbox bindings stringify numeric fields."""
    sc = env.get("status_code")
    if isinstance(sc, bool):
        return None
    if isinstance(sc, int):
        return sc
    if isinstance(sc, str) and sc.isdigit():
        return int(sc)
    return None


def run(
    api_request: Callable,
    program_id: str,
    pipeline_id: str,
    execution_id: str,
    phase_id: str,
    step_id: str,
) -> Dict[str, Any]:
    try:
        logs_dir = Path("/workspace/.logs")
        logs_dir.mkdir(parents=True, exist_ok=True)
        dispatcher_log_path = logs_dir / "dispatcher_validation.log"

        # Step 1: CM API returns a JSON envelope with the SAS redirect URL.
        try:
            raw_meta = api_request(
                service="cm",
                method="GET",
                path=(
                    f"/api/program/{program_id}/pipeline/{pipeline_id}"
                    f"/execution/{execution_id}/phase/{phase_id}/step/{step_id}"
                    f"/logs?file=dispatcherValidationLogFile"
                ),
            )
        except Exception as e:
            return {"success": False, "error": f"CM API call failed: {_redact(str(e))}"}

        envelope = _parse_envelope(raw_meta)
        if envelope is None:
            return {
                "success": False,
                "error": (
                    "Could not parse api_request envelope for dispatcherValidationLogFile "
                    f"(type={type(raw_meta).__name__})"
                ),
            }

        status = _http_status(envelope)
        if status is not None and status >= 400:
            return {
                "success": False,
                "error": f"CM API returned HTTP {status} for dispatcherValidationLogFile",
            }

        redirect_url = _extract_redirect(envelope.get("body"))
        if not redirect_url:
            return {
                "success": False,
                "error": (
                    "CM API response did not include a 'redirect' key for the dispatcher "
                    f"validation log (envelope_keys={list(envelope.keys())})"
                ),
            }

        # Step 2: Fetch the SAS-signed blob via api_request (service=cm_logs). We deliberately
        # DON'T use `save_to`: platform_tools save_to only accepts image/* or PDF (with a
        # known asset extension) and rejects octet-stream .log downloads. Requesting the log
        # inline returns the body as a UTF-8 string in the envelope, which we write to disk.
        #
        # Retry on transient SSL / EOF errors: Azure blob storage occasionally closes the TLS
        # session mid-read for larger octet-stream responses. Two extra attempts with 0.5s /
        # 1.5s backoff cover the observed jitter without adding meaningful latency on the
        # happy path.
        import time as _time
        _MISSING = object()
        raw_dl: Any = _MISSING
        last_err: Optional[str] = None
        attempts = 0
        for attempt in range(3):
            attempts = attempt + 1
            try:
                raw_dl = api_request(
                    service="cm_logs",
                    method="GET",
                    path=redirect_url,
                )
                last_err = None
                break
            except Exception as e:
                last_err = _redact(str(e))
                raw_dl = _MISSING
                if attempt < 2:
                    _time.sleep(0.5 + attempt * 1.0)  # 0.5s then 1.5s
        if raw_dl is _MISSING:
            return {
                "success": False,
                "error": f"Blob download failed after {attempts} attempt(s): {last_err}",
            }

        dl_env = _parse_envelope(raw_dl)
        if dl_env is None:
            # Envelope didn't parse — treat the raw response as log content if it's text/bytes.
            content: Optional[str] = None
            if isinstance(raw_dl, str):
                content = raw_dl
            elif isinstance(raw_dl, (bytes, bytearray)):
                try:
                    content = bytes(raw_dl).decode("utf-8", errors="replace")
                except Exception:
                    content = None
            if content is None:
                return {
                    "success": False,
                    "error": f"Blob download returned unparseable response (type={type(raw_dl).__name__})",
                }
        else:
            dl_status = _http_status(dl_env)
            if dl_status is not None and dl_status >= 400:
                return {"success": False, "error": f"Blob download returned HTTP {dl_status}"}
            body = dl_env.get("body")
            if isinstance(body, str):
                content = body
            elif isinstance(body, (bytes, bytearray)):
                content = bytes(body).decode("utf-8", errors="replace")
            else:
                # Not text — surface a clear failure instead of writing garbage and reporting success.
                return {
                    "success": False,
                    "error": (
                        "Blob download body was not a log (expected text; got "
                        f"type={type(body).__name__})"
                    ),
                }

        # Write content to disk. Wrapped in the outer try/except so disk errors
        # come back as {"success": False} rather than an unhandled OSError.
        dispatcher_log_path.write_text(content, encoding="utf-8")

    except Exception as e:
        return {"success": False, "error": f"Could not download dispatcher validation log: {_redact(str(e))}"}

    if not dispatcher_log_path.exists():
        return {"success": False, "error": "Dispatcher validation log file was not created"}

    size = dispatcher_log_path.stat().st_size
    log_lines = 0
    if size > 0:
        # Stream line-count so we don't double peak memory for multi-MB logs.
        with dispatcher_log_path.open("r", encoding="utf-8", errors="replace") as fh:
            log_lines = sum(1 for _ in fh)
    return {
        "success": True,
        "files": {"dispatcher_log": str(dispatcher_log_path)},
        "log_size_bytes": size,
        "log_lines": log_lines,
    }


if __name__ == "__main__":
    print(
        json.dumps(
            {
                "success": False,
                "error": "This script must be called from within a skill's execute_code block with api_request available.",
            }
        )
    )
    sys.exit(1)
