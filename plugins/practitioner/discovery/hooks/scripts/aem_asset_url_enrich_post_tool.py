#!/usr/bin/env python3
"""Deterministically enrich asset-search results with non-delivery URL fields.

PostToolUse hook for the `api_request` tool. Fires on the OpenAPI asset search
call (`POST .../adobe/assets/search`) and, for every asset in the response,
attaches a `_render` object with the Scene7 and author download fields needed by
Phase 5 of the discovery skill. DM-with-OpenAPI URLs are resolved separately by
`thumbnail_resolver.py` after its delivery metadata request succeeds.

Per-asset `_render` fields:
  scene7DeliveryUrl       Scene7 / DM Classic URL when PublishComplete, or null
  originalRenditionFetch  {kind, method, path} to fetch the original-rendition
                          SAS (download link), or null

The URL-construction logic covers:
  1. Scene7 / DM Classic URL is constructed (`is/image` vs `is/content`).
  2. An original-rendition download (block_download) path is exposed.

On any parsing/shape error the hook emits nothing, leaving the original tool
output untouched (hooks.json `on_failure` is `warn`).
"""
from __future__ import annotations

import json
import sys
from typing import Any, Optional
from urllib.parse import quote, urlparse


def parse_json_value(value: Any) -> Any:
    if isinstance(value, str):
        return json.loads(value)
    return value


def _with_scheme(host: str) -> str:
    """Ensure a host string carries an https:// scheme (repo:repositoryId may not)."""
    host = host.strip().rstrip("/")
    if not host:
        return host
    if not host.startswith(("http://", "https://")):
        return f"https://{host}"
    return host


def compute_render(asset: dict[str, Any]) -> Optional[dict[str, Any]]:
    """Build Scene7 and author-download fields for one search-result asset.

    Returns a `_render` dict, or None when the asset lacks a repository ID.
    """
    if not isinstance(asset, dict):
        return None

    repo = asset.get("repositoryMetadata") or {}
    meta = asset.get("assetMetadata") or {}

    repository_id = str(repo.get("repo:repositoryId") or "")
    path = str(repo.get("repo:path") or "")
    fmt = str(repo.get("dc:format") or meta.get("dc:format") or "")

    s7_status = meta.get("dam:scene7FileStatus")
    s7_domain = meta.get("dam:scene7Domain")
    s7_file = meta.get("dam:scene7File")

    if not repository_id:
        return None

    repo_base = _with_scheme(repository_id)

    is_image = fmt.startswith("image/")

    render: dict[str, Any] = {
        "scene7DeliveryUrl": None,
        "originalRenditionFetch": None,
    }

    # Scene7 / DM Classic URL (display field).
    if s7_status == "PublishComplete" and s7_domain and s7_file:
        clean_domain = _with_scheme(str(s7_domain))
        url_pattern = "is/image" if is_image else "is/content"
        s7_file = str(s7_file)
        if "/" in s7_file:
            company, rest = s7_file.split("/", 1)
            encoded = f"{company}/{quote(rest, safe='')}"
        else:
            encoded = quote(s7_file, safe="")
        render["scene7DeliveryUrl"] = f"{clean_domain}/{url_pattern}/{encoded}"

    # Author original-rendition download path. An authenticated api_request mints
    # its SAS href when the user requests a download link.
    if path:
        encoded_path = quote(path, safe="/")
        render["originalRenditionFetch"] = {
            "kind": "block_download",
            "method": "GET",
            "path": f"{repo_base}/adobe/repository{encoded_path};api=block_download",
        }

    return render


def is_asset_search(event: dict[str, Any]) -> bool:
    if event.get("tool_name") != "api_request":
        return False
    try:
        tool_input = parse_json_value(event.get("tool_input", {}))
    except (TypeError, json.JSONDecodeError):
        return False
    if not isinstance(tool_input, dict):
        return False
    if tool_input.get("service") != "aem":
        return False
    raw_path = str(tool_input.get("path", ""))
    return "/adobe/assets/search" in urlparse(raw_path).path


def get_output(event: dict[str, Any]) -> Any:
    tool_response = event.get("tool_response", {})
    if isinstance(tool_response, str):
        tool_response = json.loads(tool_response)
    if not isinstance(tool_response, dict):
        return None
    output = tool_response.get("output")
    if output is None:
        output = tool_response
    return parse_json_value(output)


def _find_results(output: Any) -> Optional[list]:
    """Locate hits.results inside the tool output, with or without a body envelope."""
    body = output
    if isinstance(output, dict) and isinstance(output.get("body"), dict):
        body = output["body"]
    if not isinstance(body, dict):
        return None
    hits = body.get("hits")
    if isinstance(hits, dict) and isinstance(hits.get("results"), list):
        return hits["results"]
    if isinstance(hits, list):
        return hits
    return None


def transform(event: dict[str, Any]) -> Optional[dict[str, str]]:
    if not is_asset_search(event):
        return None
    try:
        output = get_output(event)
    except (TypeError, json.JSONDecodeError):
        return None

    results = _find_results(output)
    if not results:
        return None

    enriched = False
    for asset in results:
        if not isinstance(asset, dict):
            continue
        try:
            render = compute_render(asset)
        except Exception:
            render = None
        if render is not None:
            asset["_render"] = render
            enriched = True

    if not enriched:
        return None
    return {"updated_tool_output": json.dumps(output)}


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
