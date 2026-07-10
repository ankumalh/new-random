#!/usr/bin/env python3
"""
Download Code Quality step logs from Cloud Manager.

Downloads files based on pipeline type:

Full-stack pipelines:
1. project_issues.csv (default logs endpoint redirect) — SonarQube issues report
2. code_quality_scan.log (via ?file=sonarLogFile parameter) — detailed scan logs

Web-tier pipelines (when is_webtier=True):
1. dispatcher_validation.log (via ?file=dispatcherValidationLogFile) — dispatcher config validation
2. Fallback to project_issues.csv if dispatcher log unavailable

Usage:
    from download_codequality_logs import run as download_codequality_logs

    result = download_codequality_logs(
        api_request,
        program_id="12345",
        pipeline_id="67890",
        execution_id="123",
        phase_id="456",
        step_id="789",
        is_webtier=False,  # Set to True for web-tier pipelines
    )
    print(result)

Returns:
    {"success": True, "files": {"csv": "...", "log": "...", "dispatcher_log": "..."}, "pipeline_type": "full-stack|web-tier"}
    or
    {"success": False, "error": "..."}
"""

import json
import os
import sys
from pathlib import Path
from typing import Any, Callable, Dict, Optional


def run(
    api_request: Callable,
    program_id: str,
    pipeline_id: str,
    execution_id: str,
    phase_id: str,
    step_id: str,
    is_webtier: bool = False,
) -> Dict[str, Any]:
    """
    Download Code Quality step logs.

    Args:
        api_request: The PTC-injected api_request callable
        program_id: Cloud Manager program ID
        pipeline_id: Pipeline ID
        execution_id: Execution ID
        phase_id: Phase ID containing the codeQuality step
        step_id: Step ID for the codeQuality step
        is_webtier: If True, download dispatcher validation logs instead of SonarQube logs

    Returns:
        Success dict with file paths or error dict
    """
    logs_dir = Path("/workspace/.logs")
    logs_dir.mkdir(parents=True, exist_ok=True)

    csv_path = logs_dir / "project_issues.csv"
    log_path = logs_dir / "code_quality_scan.log"
    dispatcher_log_path = logs_dir / "dispatcher_validation.log"

    result = {"success": True, "files": {}, "pipeline_type": "web-tier" if is_webtier else "full-stack"}

    # Step 1: For web-tier pipelines, try to download dispatcher validation log first
    dispatcher_downloaded = False
    if is_webtier:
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
                result["files"]["dispatcher_log"] = str(dispatcher_log_path)
                dispatcher_downloaded = True
            elif isinstance(dispatcher_response, bytes):
                dispatcher_log_path.write_bytes(dispatcher_response)
                result["files"]["dispatcher_log"] = str(dispatcher_log_path)
                dispatcher_downloaded = True
            else:
                result["files"]["dispatcher_log"] = None
                result["dispatcher_warning"] = "Dispatcher validation log not available or unexpected format"
        except Exception as e:
            result["files"]["dispatcher_log"] = None
            result["dispatcher_warning"] = f"Could not download dispatcher validation log: {str(e)}"

    # Step 2: Fetch logs metadata (contains redirect URL for CSV) - skip if web-tier and dispatcher log succeeded
    if is_webtier and dispatcher_downloaded:
        # For web-tier with successful dispatcher log, we can skip the CSV download
        result["success"] = True
        dispatcher_size = dispatcher_log_path.stat().st_size if dispatcher_log_path.exists() else 0
        result["dispatcher_log_size_bytes"] = dispatcher_size
        result["dispatcher_log_lines"] = (
            len(dispatcher_log_path.read_text(encoding="utf-8").splitlines())
            if dispatcher_log_path.exists() and dispatcher_size > 0
            else 0
        )
        return result

    # For full-stack pipelines or web-tier fallback, download the standard logs
    try:
        metadata_response = api_request(
            service="cm",
            method="GET",
            path=f"/api/program/{program_id}/pipeline/{pipeline_id}/execution/{execution_id}/phase/{phase_id}/step/{step_id}/logs",
        )
    except Exception as e:
        return {
            "success": False,
            "error": f"Failed to fetch logs metadata: {str(e)}",
            "pipeline_type": result["pipeline_type"],
        }

    # Step 3: Download project_issues.csv (via redirect URL)
    csv_downloaded = False
    if isinstance(metadata_response, dict) and "redirect" in metadata_response:
        redirect_url = metadata_response["redirect"]
        try:
            # The redirect URL is a pre-signed Azure Blob Storage URL
            csv_response = api_request(
                service="cm_logs",
                method="GET",
                path=redirect_url,  # Full URL passed as path
            )

            # Write CSV to disk
            if isinstance(csv_response, str):
                csv_path.write_text(csv_response, encoding="utf-8")
                result["files"]["csv"] = str(csv_path)
                csv_downloaded = True
            elif isinstance(csv_response, bytes):
                csv_path.write_bytes(csv_response)
                result["files"]["csv"] = str(csv_path)
                csv_downloaded = True
            else:
                result["files"]["csv"] = None
                result["csv_error"] = "Unexpected response type for CSV"
        except Exception as e:
            result["files"]["csv"] = None
            result["csv_error"] = f"Failed to download CSV: {str(e)}"
    else:
        result["files"]["csv"] = None
        result["csv_error"] = "No redirect URL in metadata response"

    # Step 4: Download code_quality_scan.log (via ?file=sonarLogFile parameter) - skip for web-tier
    log_downloaded = False
    if not is_webtier:
        try:
        log_response = api_request(
            service="cm",
            method="GET",
            path=f"/api/program/{program_id}/pipeline/{pipeline_id}/execution/{execution_id}/phase/{phase_id}/step/{step_id}/logs?file=sonarLogFile",
        )

        # Handle potential redirect for log file too
        if isinstance(log_response, dict) and "redirect" in log_response:
            log_redirect_url = log_response["redirect"]
            log_response = api_request(
                service="cm_logs",
                method="GET",
                path=log_redirect_url,
            )

        # Write log to disk
        if isinstance(log_response, str):
            log_path.write_text(log_response, encoding="utf-8")
            result["files"]["log"] = str(log_path)
            log_downloaded = True
        elif isinstance(log_response, bytes):
            log_path.write_bytes(log_response)
            result["files"]["log"] = str(log_path)
            log_downloaded = True
            else:
                result["files"]["log"] = None
                result["log_warning"] = "Scan log not available or unexpected format"
        except Exception as e:
            result["files"]["log"] = None
            result["log_warning"] = f"Could not download scan log (non-critical): {str(e)}"

    # Success criteria: at least CSV was downloaded (or dispatcher log for web-tier)
    if not csv_downloaded and not (is_webtier and dispatcher_downloaded):
        result["success"] = False
        if is_webtier:
            result["error"] = "Failed to download dispatcher validation log or fallback project_issues.csv"
        else:
            result["error"] = result.get("csv_error", "Failed to download project_issues.csv")
        return result

    # CSV downloaded successfully
    if csv_downloaded:
        csv_size = csv_path.stat().st_size if csv_path.exists() else 0
        result["csv_size_bytes"] = csv_size
        result["csv_lines"] = (
            len(csv_path.read_text(encoding="utf-8").splitlines())
            if csv_path.exists() and csv_size > 0
            else 0
        )

    if log_path.exists():
        log_size = log_path.stat().st_size
        result["log_size_bytes"] = log_size

    if dispatcher_log_path.exists() and dispatcher_downloaded:
        dispatcher_size = dispatcher_log_path.stat().st_size
        result["dispatcher_log_size_bytes"] = dispatcher_size
        result["dispatcher_log_lines"] = (
            len(dispatcher_log_path.read_text(encoding="utf-8").splitlines())
            if dispatcher_size > 0
            else 0
        )

    return result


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
