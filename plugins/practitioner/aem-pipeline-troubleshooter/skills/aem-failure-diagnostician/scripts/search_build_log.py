#!/usr/bin/env python3
"""Search an AEM Cloud Manager build step log for error patterns.

Scans the log for known build-failure signatures, captures surrounding context,
and extracts source-file references (path:line) embedded in matched lines.
Emits a single JSON document to stdout.

Output schema:
    {
      "success": true,
      "log_path": "<path>",
      "total_lines": <int>,
      "matches": [
        {
          "line_no": <int>,
          "pattern": "<regex that matched>",
          "excerpt": "<matched line>",
          "context_before": ["...", "..."],
          "context_after":  ["...", "..."]
        }
      ],
      "file_refs": [
        {
          "log_line": <int>,
          "path_hint": "<file path as it appeared in the log>",
          "src_line": <int|null>
        }
      ]
    }

On failure:
    {"success": false, "error": "<message>"}
    exit code 1.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

DEFAULT_PATTERNS: tuple[str, ...] = (
    r"\[ERROR\] BUILD FAILURE",
    r"BUILD FAILURE",
    r"\[ERROR\] Failed to execute goal",
    r"Compilation failure",
    r"cannot find symbol",
    r"package [\w\.]+ does not exist",
    r"incompatible types",
    r"class .* is public, should be declared in a file named",
    r"Could not resolve dependencies",
    r"Could not find artifact",
    r"Failure to find",
    r"Could not transfer artifact",
    r"No versions available for",
    r"OutOfMemoryError",
    r"Tests run: \d+, Failures: \d+, Errors: \d+",
)

# Matches things like:
#   /path/to/Foo.java:[42,15]
#   path/to/Foo.java:42
#   at com.example.Foo.bar(Foo.java:42)
FILE_REF_RE = re.compile(
    r"(?P<path>[\w/\-\.]+\.(?:java|xml|js|ts|jsx|tsx|properties|yaml|yml|conf|json))"
    r"(?::\[?(?P<line>\d+)(?:,\d+)?\]?)?"
)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        prog="search_build_log.py",
        description=(
            "Scan an AEM Cloud Manager build step log for error patterns. "
            "Outputs JSON with matched lines, surrounding context, and extracted "
            "source file references. Designed to be invoked by the "
            "aem-failure-diagnostician skill."
        ),
    )
    p.add_argument("log_path", help="Path to the step log file to scan.")
    p.add_argument(
        "--context",
        type=int,
        default=5,
        help="Number of lines of context before/after each match (default: 5).",
    )
    p.add_argument(
        "--max-matches",
        type=int,
        default=20,
        help="Maximum matches to return (default: 20). Earlier matches win.",
    )
    p.add_argument(
        "--pattern",
        action="append",
        default=None,
        help=(
            "Override the default pattern set. Pass one regex per --pattern flag. "
            "If omitted, uses a built-in set covering build + dependency failures."
        ),
    )
    return p.parse_args(argv)


def scan(
    lines: list[str],
    patterns: tuple[str, ...],
    context: int,
    max_matches: int,
) -> tuple[list[dict], list[dict]]:
    compiled = [(p, re.compile(p)) for p in patterns]
    matches: list[dict] = []
    file_refs: list[dict] = []

    for i, raw in enumerate(lines):
        line = raw.rstrip("\n")
        if len(matches) >= max_matches:
            break

        for pattern_src, pattern in compiled:
            if pattern.search(line):
                start = max(0, i - context)
                end = min(len(lines), i + context + 1)
                matches.append({
                    "line_no": i + 1,
                    "pattern": pattern_src,
                    "excerpt": line,
                    "context_before": [l.rstrip("\n") for l in lines[start:i]],
                    "context_after": [l.rstrip("\n") for l in lines[i + 1:end]],
                })
                # Extract any file references on this matched line.
                for m in FILE_REF_RE.finditer(line):
                    file_refs.append({
                        "log_line": i + 1,
                        "path_hint": m.group("path"),
                        "src_line": int(m.group("line")) if m.group("line") else None,
                    })
                break  # one pattern per line is enough

    # Dedupe file_refs by (path_hint, src_line) while preserving order.
    seen: set[tuple[str, int | None]] = set()
    unique_refs: list[dict] = []
    for ref in file_refs:
        key = (ref["path_hint"], ref["src_line"])
        if key not in seen:
            seen.add(key)
            unique_refs.append(ref)

    return matches, unique_refs


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    log_path = Path(args.log_path)
    if not log_path.exists():
        json.dump({"success": False, "error": f"log file not found: {log_path}"}, sys.stdout)
        sys.stdout.write("\n")
        return 1
    if not log_path.is_file():
        json.dump({"success": False, "error": f"not a file: {log_path}"}, sys.stdout)
        sys.stdout.write("\n")
        return 1

    try:
        with log_path.open("r", encoding="utf-8", errors="replace") as fh:
            lines = fh.readlines()
    except OSError as exc:
        json.dump({"success": False, "error": f"failed to read log: {exc}"}, sys.stdout)
        sys.stdout.write("\n")
        return 1

    patterns = tuple(args.pattern) if args.pattern else DEFAULT_PATTERNS
    matches, file_refs = scan(lines, patterns, args.context, args.max_matches)

    json.dump({
        "success": True,
        "log_path": str(log_path),
        "total_lines": len(lines),
        "matches": matches,
        "file_refs": file_refs,
    }, sys.stdout)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
