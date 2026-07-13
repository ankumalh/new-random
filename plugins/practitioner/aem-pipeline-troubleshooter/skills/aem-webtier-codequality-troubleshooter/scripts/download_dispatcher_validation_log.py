#!/usr/bin/env python3
"""
Download dispatcher validation log from Cloud Manager for web-tier pipeline codeQuality step.

Usage:
    from download_dispatcher_validation_log import run as download_dispatcher_validation_log

    result = download_dispatcher_validation_log(
        api_request,
        program_id="12345",
        pipeline_id="67890",
        execution_id="123",
        phase_id="456",
        step_id="789",
    )
    print(result)

Returns:
    {"success": True, "files": {"dispatcher_log": "..."}, "log_lines": count}
    or
    {"success": False, "error": "..."}
"""

import json
import sys
from pathlib import Path
from typing import Any, Callable, Dict


def run(
    api_request: Callable,
    program_id: str,
    pipeline_id: str,
    execution_id: str,
    phase_id: str,
    step_id: str,
) -> Dict[str, Any]:
    """
    Download dispatcher validation log for web-tier pipelines.

    Args:
        api_request: The PTC-injected api_request callable
        program_id: Cloud Manager program ID
        pipeline_id: Pipeline ID
        execution_id: Execution ID
        phase_id: Phase ID containing the codeQuality step
        step_id: Step ID for the codeQuality step

    Returns:
        Success dict with file paths or error dict
    """
    logs_dir = Path("/workspace/.logs")
    logs_dir.mkdir(parents=True, exist_ok=True)

    dispatcher_log_path = logs_dir / "dispatcher_validation.log"

    # Download dispatcher validation log
    try:
        dispatcher_response = api_request(
            service="cm",
            method="GET",
            path=f"/api/program/{program_id}/pipeline/{pipeline_id}/execution/{execution_id}/phase/{phase_id}/step/{step_id}/logs?file=dispatcherValidationLogFile",
        )

        # Handle potential redirect for dispatcher log
        if isinstance(dispatcher_response, dict) and "redirect" in dispatcher_response:
            dispatcher_redirect_url = dispatcher_response["redirect"]
            dispatcher_response = api_request(
                service="cm_logs",
                method="GET",
                path=dispatcher_redirect_url,
            )

        # Write dispatcher log to disk
        if isinstance(dispatcher_response, str):
            dispatcher_log_path.write_text(dispatcher_response, encoding="utf-8")
        elif isinstance(dispatcher_response, bytes):
            dispatcher_log_path.write_bytes(dispatcher_response)
        else:
            return {
                "success": False,
                "error": "Dispatcher validation log not available or unexpected format",
            }

    except Exception as e:
        return {
            "success": False,
            "error": f"Could not download dispatcher validation log: {str(e)}",
        }

    # Calculate log statistics
    if dispatcher_log_path.exists():
        dispatcher_size = dispatcher_log_path.stat().st_size
        log_lines = 0
        if dispatcher_size > 0:
            log_lines = len(dispatcher_log_path.read_text(encoding="utf-8").splitlines())

        return {
            "success": True,
            "files": {
                "dispatcher_log": str(dispatcher_log_path)
            },
            "log_size_bytes": dispatcher_size,
            "log_lines": log_lines,
        }
    else:
        return {
            "success": False,
            "error": "Dispatcher validation log file was not created",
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
