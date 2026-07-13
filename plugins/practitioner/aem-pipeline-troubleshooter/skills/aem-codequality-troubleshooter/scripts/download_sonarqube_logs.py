#!/usr/bin/env python3
"""
Download SonarQube logs from Cloud Manager for non-web-tier pipeline codeQuality step.

Downloads:
1. project_issues.csv (SonarQube issues report)
2. code_quality_scan.log (detailed scan logs)

Usage:
    from download_sonarqube_logs import run as download_sonarqube_logs

    result = download_sonarqube_logs(
        api_request,
        program_id="12345",
        pipeline_id="67890",
        execution_id="123",
        phase_id="456",
        step_id="789",
    )
    print(result)

Returns:
    {"success": True, "files": {"csv": "...", "log": "..."}}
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
    Download SonarQube logs for non-web-tier pipelines (FULL_STACK_MANAGED, FRONTEND, CONFIG).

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

    csv_path = logs_dir / "project_issues.csv"
    log_path = logs_dir / "code_quality_scan.log"

    result = {"success": True, "files": {}}

    # Step 1: Fetch logs metadata (contains redirect URL for CSV)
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
        }

    # Step 2: Download project_issues.csv (via redirect URL)
    csv_downloaded = False
    if isinstance(metadata_response, dict) and "redirect" in metadata_response:
        redirect_url = metadata_response["redirect"]
        try:
            # The redirect URL is a pre-signed Azure Blob Storage URL
            csv_response = api_request(
                service="cm_logs",
                method="GET",
                path=redirect_url,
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

    # Step 3: Download code_quality_scan.log (via ?file=sonarLogFile parameter)
    log_downloaded = False
    try:
        log_response = api_request(
            service="cm",
            method="GET",
            path=f"/api/program/{program_id}/pipeline/{pipeline_id}/execution/{execution_id}/phase/{phase_id}/step/{step_id}/logs?file=sonarLogFile",
        )

        # Handle potential redirect for log file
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

    # Success criteria: at least CSV was downloaded
    if not csv_downloaded:
        result["success"] = False
        result["error"] = result.get("csv_error", "Failed to download project_issues.csv")
        return result

    # CSV downloaded successfully - calculate statistics
    if csv_downloaded:
        csv_size = csv_path.stat().st_size if csv_path.exists() else 0
        result["csv_size_bytes"] = csv_size
        result["csv_lines"] = (
            len(csv_path.read_text(encoding="utf-8").splitlines())
            if csv_path.exists() and csv_size > 0
            else 0
        )

    if log_path.exists() and log_downloaded:
        log_size = log_path.stat().st_size
        result["log_size_bytes"] = log_size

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
