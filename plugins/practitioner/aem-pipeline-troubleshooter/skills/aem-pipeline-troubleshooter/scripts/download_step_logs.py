#!/usr/bin/env python3
"""Download Cloud Manager pipeline step logs and persist them to disk.

This module is meant to be IMPORTED from an ``execute_code`` block in the
orchestrator SKILL.md, not run standalone. The reason: it depends on the
PTC-injected ``api_request`` callable that is only available inside an
``execute_code`` sandbox — a plain bash subprocess does not have access to
the platform's API gateway. So we don't expose a CLI; instead we expose a
single function ``run(api_request, ...)`` that takes the platform's
``api_request`` as an explicit dependency.

Workflow:
    1. Call CM ``.../logs`` endpoint to retrieve a one-shot Azure Blob
       redirect URL (the URL itself carries a SAS token).
    2. Call the ``cm_logs`` dynamic api_config (host-allowlisted to
       ``core.windows.net``) with that URL as the path. The response body
       IS the raw log text.
    3. Write the log to ``/workspace/.logs/step_logs.txt`` (dot-prefix, so
       the platform's file_sync intentionally skips it — the log stays
       local to the current subagent invocation, where it's needed, and
       does not pollute artifact storage).

Returns a JSON-serialisable dict with success / size_bytes / output_path,
or ``{"success": False, "error": ...}`` on failure. The caller (the
orchestrator's execute_code block) prints the dict so the LLM can confirm
the result before proceeding.

Why this module exists separately:
    - Keeps the orchestrator's SKILL.md Phase 3 to a 3-line execute_code
      snippet (import + call + print), rather than 25 lines of inline
      networking + parsing + file I/O.
    - Centralises the api_request envelope-unwrapping pattern in one place
      so it cannot drift between callers.
"""
from __future__ import annotations

import os
from typing import Any, Callable


DEFAULT_OUTPUT_PATH = "/workspace/.logs/step_logs.txt"


def _unwrap(resp: Any) -> Any:
    """Return the body of an api_request response.

    Inside execute_code, api_request returns a Python dict of shape
    ``{"status_code": int, "body": <parsed>, "error": ..., "elapsed_s": ...}``.
    We expect dict — no json.loads needed.
    """
    if not isinstance(resp, dict):
        raise TypeError(f"expected dict from api_request, got {type(resp).__name__}")
    body = resp.get("body")
    if body is None:
        raise ValueError(
            f"api_request returned no body. status={resp.get('status_code')!r}, "
            f"error={resp.get('error')!r}"
        )
    return body


def run(
    api_request: Callable[..., Any],
    *,
    program_id: str,
    pipeline_id: str,
    execution_id: str,
    phase_id: str,
    step_id: str,
    output_path: str = DEFAULT_OUTPUT_PATH,
) -> dict[str, Any]:
    """Download the step log to ``output_path`` and return a result dict.

    Args:
        api_request: The PTC-injected api_request callable (passed in by
            the execute_code block; not imported here because it does not
            exist outside the sandbox).
        program_id, pipeline_id, execution_id, phase_id, step_id: Cloud
            Manager coordinates identifying the step.
        output_path: Where to write the log. Defaults to a dot-prefix path
            (``/workspace/.logs/step_logs.txt``) so file_sync skips it.

    Returns:
        ``{"success": True, "output_path": ..., "size_bytes": ..., "lines": ...}``
        on success, or ``{"success": False, "error": ...}`` on failure.
    """
    try:
        # Step 1 — get the Azure Blob redirect URL from CM.
        resp = api_request(
            service="cm",
            path=(
                f"api/program/{program_id}/pipeline/{pipeline_id}"
                f"/execution/{execution_id}/phase/{phase_id}/step/{step_id}/logs"
            ),
            method="GET",
        )
        body = _unwrap(resp)
        redirect_url = body.get("redirect") if isinstance(body, dict) else None
        if not redirect_url:
            return {
                "success": False,
                "error": f"CM logs endpoint did not return a redirect URL; body keys={list(body) if isinstance(body, dict) else type(body).__name__}",
            }

        # Step 2 — fetch the log bytes via cm_logs.
        log_resp = api_request(service="cm_logs", path=redirect_url, method="GET")
        log_content = _unwrap(log_resp)
        if not isinstance(log_content, str):
            log_content = str(log_content)

        # Step 3 — make sure the dot-prefix log dir exists, then write.
        log_dir = os.path.dirname(output_path) or "."
        os.makedirs(log_dir, exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as fh:
            fh.write(log_content)

        return {
            "success": True,
            "output_path": output_path,
            "size_bytes": len(log_content),
            "lines": log_content.count("\n") + (0 if log_content.endswith("\n") else 1),
        }
    except Exception as exc:  # noqa: BLE001 — return error rather than raising into LLM context
        return {"success": False, "error": f"{type(exc).__name__}: {exc}"}
