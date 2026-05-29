#!/usr/bin/env python3
from __future__ import annotations

import json
import re
import sys
from typing import Any
from urllib.parse import parse_qs, urlparse

from rapidfuzz import fuzz


TOP_N = 15
TITLE_WEIGHT = 1.0
PATH_WEIGHT = 0.7


def parse_json_value(value: Any) -> Any:
    if isinstance(value, str):
        return json.loads(value)
    return value


def normalize_tag_path(path: str) -> str:
    clean_path = path.removeprefix("/content/cq:tags/").removeprefix("/content/cq:tags")

    if "/" in clean_path and ":" not in clean_path:
        namespace, remainder = clean_path.split("/", 1)
        clean_path = f"{namespace}:{remainder}"

    if clean_path == "default":
        return ""
    return clean_path.removeprefix("default:")


def query_from_fulltext(fulltext: str) -> str:
    terms = []
    for term in re.split(r"\s+OR\s+", fulltext.strip(), flags=re.IGNORECASE):
        term = term.strip()
        if term.endswith("~"):
            term = term[:-1]
        if term:
            terms.append(term)
    return " ".join(terms)


def score_tag(query: str, tag: dict[str, str]) -> float:
    query_lower = query.lower()
    title = tag.get("title", "").lower()
    path = tag.get("path", "").lower()

    return max(
        fuzz.ratio(query_lower, title) * TITLE_WEIGHT,
        fuzz.partial_ratio(query_lower, title) * TITLE_WEIGHT * 0.9,
        fuzz.ratio(query_lower, path) * PATH_WEIGHT,
        fuzz.partial_ratio(query_lower, path) * PATH_WEIGHT * 0.9,
    )


def get_valid_tag_request(event: dict[str, Any]) -> tuple[str, int] | None:
    if event.get("tool_name") != "api_request":
        return None

    try:
        tool_input = parse_json_value(event.get("tool_input", {}))
    except (TypeError, json.JSONDecodeError):
        return None

    if not isinstance(tool_input, dict):
        return None

    if tool_input.get("service") != "aem":
        return None

    method = tool_input.get("method", "GET")
    if str(method).upper() != "GET":
        return None

    raw_path = str(tool_input.get("path", ""))
    parsed = urlparse(raw_path)
    if parsed.path != "/bin/querybuilder.json":
        return None

    params = parse_qs(parsed.query, keep_blank_values=True)
    if params.get("type", [""])[0] != "cq:Tag":
        return None
    if params.get("path", [""])[0] != "/content/cq:tags":
        return None

    match_query = params.get("match_query", [""])[0].strip()
    fulltext = params.get("fulltext", [""])[0].strip()
    if match_query:
        query = match_query
    elif fulltext:
        query = query_from_fulltext(fulltext)
    else:
        return None

    if not query:
        return None

    limit_values = params.get("tag_match_limit", [])
    if limit_values:
        try:
            top_n = max(1, min(100, int(limit_values[0])))
        except ValueError:
            top_n = TOP_N
    else:
        top_n = TOP_N

    return query, top_n


def get_api_response(event: dict[str, Any]) -> dict[str, Any]:
    tool_response = event.get("tool_response", {})
    if isinstance(tool_response, str):
        tool_response = json.loads(tool_response)
    if not isinstance(tool_response, dict):
        return {}

    output = tool_response.get("output")
    if output is None:
        output = tool_response
    return parse_json_value(output)


def transform(event: dict[str, Any]) -> dict[str, str] | None:
    request = get_valid_tag_request(event)
    if request is None:
        return None

    query, top_n = request

    try:
        response = get_api_response(event)
    except (TypeError, json.JSONDecodeError):
        return {"updated_tool_output": "[]"}

    if not isinstance(response, dict):
        return {"updated_tool_output": "[]"}
    if response.get("error") or response.get("status_code") != 200:
        return {"updated_tool_output": "[]"}

    body = response.get("body", {})
    hits = body.get("hits", []) if isinstance(body, dict) else []
    if not hits:
        return {"updated_tool_output": "[]"}

    tags = []
    for hit in hits:
        if not isinstance(hit, dict):
            continue

        hit_path = str(hit.get("jcr:path", ""))
        title = str(hit.get("jcr:title", ""))
        if not title:
            last_segment = hit_path.rstrip("/").rsplit("/", 1)[-1]
            title = last_segment.replace("-", " ").replace("_", " ").title()

        clean_path = normalize_tag_path(hit_path)
        if clean_path:
            tags.append({"path": clean_path, "title": title})

    if not tags:
        return {"updated_tool_output": "[]"}

    query_lower = query.lower()
    scored = [(tag, score_tag(query, tag)) for tag in tags]
    scored.sort(
        key=lambda item: (
            item[1],
            fuzz.ratio(query_lower, item[0]["title"].lower()),
            fuzz.ratio(query_lower, item[0]["path"].lower()),
        ),
        reverse=True,
    )
    top_tags = [[tag["title"], tag["path"]] for tag, _score in scored[:top_n]]
    return {"updated_tool_output": json.dumps(top_tags)}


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
