#!/usr/bin/env python3
"""
Checkout a Cloud Manager git branch into a local workspace.

Reads credentials from /workspace/git_credentials.json (written by Phase 0c),
shallow-clones the specified branch (depth=1, all blobs), and checks it out into
a target directory. Configures git identity so subsequent commits work.

The clone target defaults to /workspace/.repo — a dot-prefix path that the
platform's file_sync hook intentionally skips, so the working tree stays local
to this agent invocation and does not pollute artifact storage.

Usage:
    python3 checkout_branch.py
    python3 checkout_branch.py --target /workspace/.repo --creds /workspace/git_credentials.json

Exit codes:
    0  -> {"success": true, "target": ..., "branch": ..., "file_count": ..., "identity_configured": true}
    1  -> {"success": false, "error": "..."}

The credentialed git URL is read from the credentials file and passed directly to git
as the remote URL. Any error output containing credentials is masked before being
included in the JSON error field. The script NEVER prints raw credentials.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

DEFAULT_CREDS = "/workspace/git_credentials.json"
DEFAULT_TARGET = "/workspace/.repo"
DEFAULT_IDENTITY_EMAIL = "aem-codeveloper-plugin@adobe.com"
DEFAULT_IDENTITY_NAME = "AEM Coding Plugin"

_CRED_URL_RE = re.compile(r"(https?://)([^:/\s]+):([^@/\s]+)@")


def mask(text: str) -> str:
    """Scrub credentialed-URL passwords from any text before printing."""
    if not text:
        return text
    return _CRED_URL_RE.sub(r"\1***:***@", text)


def _fail(msg: str) -> None:
    json.dump({"success": False, "error": mask(msg)}, sys.stdout)
    sys.stdout.write("\n")
    sys.exit(1)


def _run(
    cmd: list[str],
    cwd: str | None = None,
    timeout: int = 300,
) -> subprocess.CompletedProcess[str]:
    try:
        r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired as exc:
        _fail(f"{' '.join(cmd[:2])} timed out after {timeout}s: {exc}")
    if r.returncode != 0:
        _fail(f"{' '.join(cmd[:2])} failed (rc={r.returncode}): {mask(r.stderr.strip())}")
    return r


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        prog="checkout_branch.py",
        description="Shallow-clone a Cloud Manager git branch into a workspace directory.",
    )
    p.add_argument(
        "--creds", default=DEFAULT_CREDS,
        help=f"Path to credentials JSON (default: {DEFAULT_CREDS}).",
    )
    p.add_argument(
        "--target", default=DEFAULT_TARGET,
        help=f"Directory to clone into (default: {DEFAULT_TARGET}). Wiped first if it exists.",
    )
    p.add_argument(
        "--identity-email", default=DEFAULT_IDENTITY_EMAIL,
        help=f"Git user.email for commits (default: {DEFAULT_IDENTITY_EMAIL}).",
    )
    p.add_argument(
        "--identity-name", default=DEFAULT_IDENTITY_NAME,
        help=f"Git user.name for commits (default: {DEFAULT_IDENTITY_NAME!r}).",
    )
    p.add_argument(
        "--fetch-timeout", type=int, default=300,
        help="Timeout in seconds for the git fetch step (default: 300).",
    )
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    creds_path = Path(args.creds)
    if not creds_path.is_file():
        _fail(f"credentials file not found: {creds_path}")

    try:
        with creds_path.open("r", encoding="utf-8") as fh:
            creds = json.load(fh)
    except (OSError, json.JSONDecodeError) as exc:
        _fail(f"failed to read credentials: {exc}")

    git_url = creds.get("git_url")
    if not git_url:
        _fail("credentials missing 'git_url' — run Phase 0c first")

    branch = creds.get("branch")
    if not branch:
        _fail("credentials missing 'branch' — write the selected branch to git_credentials.json first")

    target = args.target

    if os.path.exists(target):
        try:
            shutil.rmtree(target)
        except OSError as exc:
            _fail(f"could not remove existing target {target}: {exc}")

    try:
        os.makedirs(target, exist_ok=True)
    except OSError as exc:
        _fail(f"could not create target {target}: {exc}")

    _run(["git", "init"], cwd=target)
    _run(["git", "remote", "add", "origin", git_url], cwd=target)
    _run(
        ["git", "fetch", "--depth", "1", "origin", branch],
        cwd=target,
        timeout=args.fetch_timeout,
    )
    _run(["git", "checkout", "FETCH_HEAD"], cwd=target)
    _run(["git", "config", "user.email", args.identity_email], cwd=target)
    _run(["git", "config", "user.name", args.identity_name], cwd=target)

    ls = subprocess.run(["git", "ls-files"], cwd=target, capture_output=True, text=True)
    file_count = len(ls.stdout.splitlines()) if ls.returncode == 0 else 0

    json.dump(
        {
            "success": True,
            "target": target,
            "branch": branch,
            "file_count": file_count,
            "identity_configured": True,
        },
        sys.stdout,
    )
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
