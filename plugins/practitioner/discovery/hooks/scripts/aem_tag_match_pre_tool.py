#!/usr/bin/env python3
"""PreToolUse hook: rewrite fulltext param to OR-separated terms for tag queries."""
from __future__ import annotations

import json
import sys
from urllib.parse import parse_qs, urlencode, urlparse, urlunparse


def rewrite_fulltext_with_or(fulltext: str) -> str:
    """Split fulltext on whitespace and join with ' OR ', adding fuzzy suffix."""
    terms = fulltext.strip().split()
    if len(terms) <= 1:
        return fulltext
    return " OR ".join(f"{t}~" for t in terms if t)


def transform(event: dict) -> dict | None:
    try:
        tool_input = event.get("tool_input", {})
        if isinstance(tool_input, str):
            tool_input = json.loads(tool_input)
    except (TypeError, json.JSONDecodeError):
        return None

    if not isinstance(tool_input, dict):
        return None

    raw_path = str(tool_input.get("path", ""))
    parsed = urlparse(raw_path)
    params = parse_qs(parsed.query, keep_blank_values=True)

    fulltext_values = params.get("fulltext", [])
    if not fulltext_values or not fulltext_values[0].strip():
        return None

    original = fulltext_values[0].strip()
    rewritten = rewrite_fulltext_with_or(original)
    if rewritten == original:
        return None

    params["fulltext"] = [rewritten]
    new_query = urlencode(params, doseq=True)
    new_url = urlunparse(parsed._replace(query=new_query))

    updated = dict(tool_input)
    updated["path"] = new_url
    return {"updated_input": json.dumps(updated)}


def main() -> int:
    raw = sys.stdin.read()
    if not raw.strip():
        return 0
    try:
        event = json.loads(raw)
    except json.JSONDecodeError:
        return 0

    result = transform(event)
    if result:
        sys.stdout.write(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
