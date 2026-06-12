#!/usr/bin/env python3
"""Clone a Cloud Manager git commit at depth=1 (full blobs, no history).

Reads credentials from /workspace/git_credentials.json (written by an upstream
step), shallow-fetches the named commit (or branch HEAD), and checks it out
into a target directory. Writes JSON to stdout per the plugin script convention.

The clone target defaults to /workspace/.repo — a dot-prefix path that the
platform's file_sync hook intentionally skips, so the working tree stays local
to the current subagent invocation and does not pollute artifact storage.

Why this script exists separately:
- git is a normal CLI (no PTC tools needed) so this can be a standalone script.
- Keeps SKILL.md bodies free of subprocess/regex boilerplate.

Usage:
    python3 clone_failing_commit.py
    python3 clone_failing_commit.py --target /workspace/.repo --configure-identity

Exit codes:
    0  -> {"success": true, "target": ..., "ref": ..., "file_count": ...}
    1  -> {"success": false, "error": "..."}

The credentialed git URL is read from the creds file and used as the remote URL.
Any stderr from git that contains "https://user:pass@host" is regex-masked to
"https://***:***@host" before being included in the JSON output. The script
NEVER prints raw stderr without masking.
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
DEFAULT_IDENTITY_EMAIL = "aem-pipeline-troubleshooter@adobe.com"
DEFAULT_IDENTITY_NAME = "AEM Pipeline Troubleshooter"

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


def _run(cmd: list[str], cwd: str | None = None, timeout: int = 300) -> subprocess.CompletedProcess[str]:
    try:
        r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired as exc:
        _fail(f"{' '.join(cmd[:2])} timed out after {timeout}s: {exc}")
    if r.returncode != 0:
        _fail(f"{' '.join(cmd[:2])} failed (rc={r.returncode}): {r.stderr.strip()}")
    return r


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        prog="clone_failing_commit.py",
        description=(
            "Shallow-clone a Cloud Manager git commit (depth=1, all blobs) "
            "into a target directory using credentials saved in a JSON file."
        ),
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
        "--ref", default=None,
        help="Override which ref to fetch (default: creds['commit'] or creds['branch']).",
    )
    p.add_argument(
        "--configure-identity", action="store_true",
        help="Set git user.email and user.name on the clone — required if you intend to commit.",
    )
    p.add_argument(
        "--identity-email", default=DEFAULT_IDENTITY_EMAIL,
        help=f"Git user.email when --configure-identity is set (default: {DEFAULT_IDENTITY_EMAIL}).",
    )
    p.add_argument(
        "--identity-name", default=DEFAULT_IDENTITY_NAME,
        help=f"Git user.name when --configure-identity is set (default: {DEFAULT_IDENTITY_NAME!r}).",
    )
    p.add_argument(
        "--fetch-timeout", type=int, default=300,
        help="Timeout (seconds) for the git fetch step (default: 300).",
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
        _fail("credentials missing 'git_url'")

    ref = args.ref or creds.get("commit") or creds.get("branch")
    if not ref:
        _fail("no ref to fetch: provide --ref, or set 'commit' or 'branch' in credentials")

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
    _run(["git", "fetch", "--depth", "1", "origin", ref], cwd=target, timeout=args.fetch_timeout)
    _run(["git", "checkout", "FETCH_HEAD"], cwd=target)

    if args.configure_identity:
        _run(["git", "config", "user.email", args.identity_email], cwd=target)
        _run(["git", "config", "user.name", args.identity_name], cwd=target)

    ls = subprocess.run(["git", "ls-files"], cwd=target, capture_output=True, text=True)
    file_count = len(ls.stdout.splitlines()) if ls.returncode == 0 else 0

    json.dump({
        "success": True,
        "target": target,
        "ref": ref,
        "file_count": file_count,
        "identity_configured": bool(args.configure_identity),
    }, sys.stdout)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
