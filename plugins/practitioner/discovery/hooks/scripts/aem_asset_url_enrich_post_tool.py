#!/usr/bin/env python3
"""Deterministically enrich asset-search results with renderable URL fields.

PostToolUse hook for the `api_request` tool. Fires on the OpenAPI asset search
call (`POST .../adobe/assets/search`) and, for every asset in the response,
attaches a `_render` object with the URLs needed by Phase 5 of the discovery
skill — computed here in code rather than by the model, so URL construction is
deterministic and free of prose-math mistakes (double `https://`, wrong
`author-`/`delivery-` substitution, Scene7 encoding, etc.).

Per-asset `_render` fields:
  thumbnailUrl            ready-to-embed image URL (no network), or null
  thumbnailFetch          {kind, method, path} to fetch a SAS thumbnail when
                          thumbnailUrl is null (author block_download), or null
  deliveryUrl             DM-with-OpenAPI delivery URL (approved, delivery), or null
  scene7DeliveryUrl       Scene7 / DM Classic URL when PublishComplete, or null
  originalDeliveryUrl     DM-with-OpenAPI original delivery URL for approved
                          non-image/non-video assets, or null
  originalRenditionFetch  {kind, method, path} to fetch the original-rendition
                          SAS (download link), or null

The whole logic is a port of AO v1's `response_converter.py` +
`thumbnailrenderer.py`, with these fixes baked in:
  1. Content Hub / preview assets are no longer dropped — they fall back to the
     author block_download thumbnail like any other author asset.
  2. Approved videos get a poster (`/as/<name>.avif`) instead of nothing.
  3. Scene7 / DM Classic URL is constructed (`is/image` vs `is/content`).
  4. Approved non-image/non-video assets get an original delivery URL.
  5. An original-rendition download (block_download) path is exposed.
  6. A block_download fallback is always available when no avif can be built.
  7. Delivery eligibility is gated on author approval (`dam:status`), matching
     v1, not on the delivery-tier `dam:assetStatus`.

On any parsing/shape error the hook emits nothing, leaving the original tool
output untouched (hooks.json `on_failure` is `warn`).
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from typing import Any, Optional
from urllib.parse import quote, urlparse

THUMBNAIL_RENDITION = "cq5dam.thumbnail.319.319.png"
DELIVERY_THUMB_WIDTH = 240


def parse_json_value(value: Any) -> Any:
    if isinstance(value, str):
        return json.loads(value)
    return value


def _strip_scheme(host: str) -> str:
    """Drop any http(s):// prefix and trailing slash from a host string."""
    parsed = urlparse(host if "//" in host else f"//{host}")
    netloc = parsed.netloc or parsed.path
    return netloc.rstrip("/")


def _with_scheme(host: str) -> str:
    """Ensure a host string carries an https:// scheme (repo:repositoryId may not)."""
    host = host.strip().rstrip("/")
    if not host:
        return host
    if not host.startswith(("http://", "https://")):
        return f"https://{host}"
    return host


def _delivery_host(repository_id: str) -> str:
    """author-... -> delivery-..., scheme stripped (matches v1 delivery base)."""
    host = _strip_scheme(repository_id)
    if host.startswith("author-"):
        host = "delivery-" + host[len("author-"):]
    return host


def _is_expired(expiration_date: Optional[str]) -> bool:
    if not expiration_date:
        return False
    try:
        dt = datetime.fromisoformat(str(expiration_date).replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt < datetime.now(timezone.utc)
    except (ValueError, AttributeError):
        return False


def compute_render(asset: dict[str, Any]) -> Optional[dict[str, Any]]:
    """Pure, deterministic URL builder for a single search-result asset.

    Returns a `_render` dict, or None when the asset lacks the identifiers
    needed to build any URL (assetId + repo:repositoryId).
    """
    if not isinstance(asset, dict):
        return None

    repo = asset.get("repositoryMetadata") or {}
    meta = asset.get("assetMetadata") or {}

    asset_id = str(asset.get("assetId") or "")
    repository_id = str(repo.get("repo:repositoryId") or "")
    path = str(repo.get("repo:path") or "")
    name = str(repo.get("repo:name") or (path.rsplit("/", 1)[-1] if path else ""))
    fmt = str(repo.get("dc:format") or meta.get("dc:format") or "")

    status = meta.get("dam:status")
    activation = meta.get("dam:activationTarget")
    expiration = meta.get("prism:expirationDate")
    s7_status = meta.get("dam:scene7FileStatus")
    s7_domain = meta.get("dam:scene7Domain")
    s7_file = meta.get("dam:scene7File")

    if not asset_id or not repository_id:
        return None

    uuid = (
        asset_id[len("urn:aaid:aem:"):]
        if asset_id.startswith("urn:aaid:aem:")
        else asset_id
    )
    urn = f"urn:aaid:aem:{uuid}"
    delivery_host = _delivery_host(repository_id)
    repo_base = _with_scheme(repository_id)
    name_no_ext = name.rsplit(".", 1)[0] if "." in name else name
    name_safe = name_no_ext.replace(" ", "_")

    is_image = fmt.startswith("image/")
    is_video = fmt.startswith("video/")
    approved = status == "approved"
    deliverable = (
        approved
        and not _is_expired(expiration)
        and bool(delivery_host)
        and bool(uuid)
        and bool(name_safe)
    )

    render: dict[str, Any] = {
        "thumbnailUrl": None,
        "thumbnailFetch": None,
        "deliveryUrl": None,
        "scene7DeliveryUrl": None,
        "originalDeliveryUrl": None,
        "originalRenditionFetch": None,
    }

    # DM-with-OpenAPI delivery URLs + inline thumbnail (approved, delivery-targeted).
    if deliverable and activation == "delivery":
        if is_image:
            avif = f"https://{delivery_host}/adobe/assets/{urn}/as/{name_safe}.avif"
            render["deliveryUrl"] = avif
            render["thumbnailUrl"] = f"{avif}?width={DELIVERY_THUMB_WIDTH}"
        elif is_video:
            render["deliveryUrl"] = f"https://{delivery_host}/adobe/assets/{urn}/play"
            poster = f"https://{delivery_host}/adobe/assets/{urn}/as/{name_safe}.avif"
            render["thumbnailUrl"] = f"{poster}?width={DELIVERY_THUMB_WIDTH}"
        else:
            render["originalDeliveryUrl"] = (
                f"https://{delivery_host}/adobe/assets/{urn}/original/as/{name}"
            )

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

    # Author block_download fallbacks (need an authenticated api_request to mint a
    # SAS href). Covers Content Hub, documents, unapproved, and non-delivery assets,
    # and is the universal fallback when no avif could be built.
    if path:
        encoded_path = quote(path, safe="/")
        render["thumbnailFetch"] = {
            "kind": "block_download",
            "method": "GET",
            "path": (
                f"{repo_base}/adobe/repository{encoded_path}"
                f"/jcr:content/renditions/{THUMBNAIL_RENDITION};api=block_download"
            ),
        }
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
