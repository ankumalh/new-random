#!/usr/bin/env python3
from __future__ import annotations

import argparse
from datetime import datetime
import json
import re
import sys
from typing import Any
from urllib.parse import quote, urlparse


DEFAULT_LIMIT = 10


def parse_json_value(value: Any) -> Any:
    if isinstance(value, str):
        return json.loads(value)
    return value


def normalize_author_origin(value: Any) -> str | None:
    if not isinstance(value, str) or not value.strip():
        return None
    origin = value.strip().rstrip("/")
    if "://" not in origin:
        origin = f"https://{origin}"
    parsed = urlparse(origin)
    if not parsed.scheme or not parsed.netloc:
        return None
    return f"{parsed.scheme}://{parsed.netloc}"


def prefers_touchui(rules_text: str) -> bool:
    return bool(re.search(r"\bTouchUI\b", rules_text or "", flags=re.IGNORECASE))


def asset_value(asset: dict[str, Any], dotted_path: str) -> Any:
    if dotted_path in asset:
        return asset[dotted_path]
    if "." in dotted_path:
        head, tail = dotted_path.split(".", 1)
        nested = asset.get(head)
        if isinstance(nested, dict) and tail in nested:
            return nested[tail]
    value: Any = asset
    for part in dotted_path.split("."):
        if not isinstance(value, dict):
            return None
        value = value.get(part)
    return value


def first_value(asset: dict[str, Any], paths: list[str]) -> Any:
    for path in paths:
        value = asset_value(asset, path)
        if value not in (None, "", []):
            return value
    return None


def title_for(asset: dict[str, Any]) -> str:
    title = first_value(
        asset,
        [
            "assetMetadata.dc:title",
            "repositoryMetadata.repo:name",
            "repositoryMetadata.repo:path",
        ],
    )
    if isinstance(title, str) and title.startswith("/content/dam/"):
        return title.rsplit("/", 1)[-1]
    return str(title or "Untitled asset")


def format_bytes(value: Any) -> str | None:
    try:
        size = float(value)
    except (TypeError, ValueError):
        return None
    units = ["bytes", "KB", "MB", "GB", "TB"]
    unit_index = 0
    while size >= 1024 and unit_index < len(units) - 1:
        size /= 1024
        unit_index += 1
    if unit_index == 0:
        return f"{int(size)} bytes"
    return f"{size:.1f} {units[unit_index]}"


def format_date(value: Any) -> str | None:
    if not value:
        return None
    text = str(value)
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return text
    return parsed.date().isoformat()


def format_actor_date(date_value: Any, actor_value: Any) -> str | None:
    date_text = format_date(date_value)
    actor_text = str(actor_value) if actor_value else None
    if date_text and actor_text:
        return f"{date_text} by {actor_text}"
    return date_text or actor_text


def format_size(asset: dict[str, Any]) -> str | None:
    size = format_bytes(first_value(asset, ["repositoryMetadata.repo:size"]))
    width = first_value(asset, ["repositoryMetadata.tiff:imageWidth"])
    height = first_value(asset, ["repositoryMetadata.tiff:imageLength"])
    if size and width and height:
        return f"{size}, {width} x {height} px"
    return size


def build_path_link(
    path: str,
    author_origin: str | None,
    repository_id: Any,
    rules_text: str,
) -> str:
    repo_origin = normalize_author_origin(repository_id)
    base_origin = author_origin or repo_origin
    encoded_path = quote(path, safe="/")
    if prefers_touchui(rules_text) and base_origin:
        return f"{base_origin}/assetdetails.html{encoded_path}"

    repo_host = (repo_origin or base_origin or "").removeprefix("https://").removeprefix("http://")
    encoded_repo_host = quote(repo_host, safe="")
    experience_host = (
        "https://experience-stage.adobe.com"
        if "cmstg.adobeaemcloud.com" in repo_host
        else "https://experience.adobe.com"
    )
    return f"{experience_host}/?repoId={encoded_repo_host}#/assets/detail{encoded_path}"


def markdown_link(label: str, url: str) -> str:
    escaped_label = label.replace("[", "\\[").replace("]", "\\]")
    return f"[{escaped_label}]({url})"


def thumbnail_map(thumbnail_assets: list[Any]) -> dict[str, dict[str, Any]]:
    mapped: dict[str, dict[str, Any]] = {}
    for item in thumbnail_assets:
        if isinstance(item, dict) and isinstance(item.get("path"), str):
            mapped[item["path"]] = item
    return mapped


def render_custom_rows(asset: dict[str, Any], custom_fields: list[Any]) -> list[str]:
    rows: list[str] = []
    for field in custom_fields:
        if not isinstance(field, dict):
            continue
        label = field.get("fieldLabel") or field.get("label") or field.get("jcr_path")
        path = field.get("jcr_path") or field.get("path")
        if not label or not path:
            continue
        value = first_value(asset, [str(path), f"assetMetadata.{path}"])
        if value in (None, "", []):
            continue
        if isinstance(value, list):
            value = ", ".join(str(item) for item in value)
        rows.append(f"- **{label}:** {value}")
    return rows


def render_asset(
    index: int,
    asset: dict[str, Any],
    thumbnails_by_path: dict[str, dict[str, Any]],
    author_origin: str | None,
    rules_text: str,
    custom_fields: list[Any],
) -> str:
    repo_path = first_value(asset, ["repositoryMetadata.repo:path"])
    title = title_for(asset)
    lines = [f"**{index}. {title}**", ""]

    thumbnail = thumbnails_by_path.get(str(repo_path or ""), {})
    thumbnail_url = thumbnail.get("thumbnailUrl")
    if thumbnail_url:
        lines.extend([f"![{title}]({thumbnail_url})", ""])

    if asset.get("assetId"):
        lines.append(f"- **Asset Id:** {asset['assetId']}")
    if repo_path:
        link = build_path_link(
            str(repo_path),
            author_origin,
            first_value(asset, ["repositoryMetadata.repo:repositoryId"]),
            rules_text,
        )
        lines.append(f"- **Path:** {markdown_link(str(repo_path), link)}")
    fmt = first_value(asset, ["repositoryMetadata.dc:format", "assetMetadata.dc:format"])
    if fmt:
        lines.append(f"- **Format:** {fmt}")
    lines.append(f"- **Title:** {title}")

    size = format_size(asset)
    if size:
        lines.append(f"- **Size:** {size}")
    created = format_actor_date(
        first_value(asset, ["repositoryMetadata.repo:createDate"]),
        first_value(asset, ["repositoryMetadata.repo:createdBy"]),
    )
    if created:
        lines.append(f"- **Created:** {created}")
    modified = format_actor_date(
        first_value(asset, ["repositoryMetadata.repo:modifyDate"]),
        first_value(asset, ["repositoryMetadata.repo:modifiedBy"]),
    )
    if modified:
        lines.append(f"- **Modified:** {modified}")

    description = first_value(asset, ["assetMetadata.dc:description"])
    if description:
        lines.append(f"- **Description:** {description}")
    expiration = format_date(first_value(asset, ["assetMetadata.prism:expirationDate"]))
    if expiration:
        lines.append(f"- **Expiration Date:** {expiration}")

    delivery_url = thumbnail.get("deliveryUrl")
    if delivery_url:
        lines.append(f"- **Dynamic Media with OpenAPI URL:** [link]({delivery_url})")
    render = asset.get("_render") if isinstance(asset.get("_render"), dict) else {}
    scene7_url = render.get("scene7DeliveryUrl")
    if scene7_url:
        lines.append(f"- **Dynamic Media URL:** [link]({scene7_url})")
    original_delivery_url = thumbnail.get("originalDeliveryUrl")
    if original_delivery_url:
        lines.append(f"- **Original Delivery URL (DM OpenAPI):** [link]({original_delivery_url})")

    lines.extend(render_custom_rows(asset, custom_fields))
    return "\n".join(lines)


def render_assets_markdown(
    author_url: str,
    assets: list[Any],
    thumbnail_assets: list[Any] | None = None,
    rules_text: str = "",
    custom_fields: list[Any] | None = None,
    limit: int | None = None,
) -> str:
    author_origin = normalize_author_origin(author_url)
    rendered_assets = [asset for asset in assets if isinstance(asset, dict)]
    if limit is not None:
        rendered_assets = rendered_assets[: max(limit, 0)]
    thumbnails_by_path = thumbnail_map(thumbnail_assets or [])
    fields = custom_fields or []
    return "\n\n".join(
        render_asset(index, asset, thumbnails_by_path, author_origin, rules_text, fields)
        for index, asset in enumerate(rendered_assets, start=1)
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Render AEM asset search results as markdown.")
    parser.add_argument("aem_author_url")
    parser.add_argument("--assets", required=True, help="JSON array of asset search result objects")
    parser.add_argument(
        "--thumbnail-assets",
        default="[]",
        help="JSON array from thumbnail_resolver.py result.assets",
    )
    parser.add_argument(
        "--rules-text",
        default="",
        help="Contents of assets-discovery-rules.md, when present",
    )
    parser.add_argument(
        "--custom-fields",
        default="[]",
        help="JSON array of custom fields to render, each with label/fieldLabel and path/jcr_path",
    )
    parser.add_argument("--limit", type=int, default=None)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        assets = parse_json_value(args.assets)
        thumbnail_assets = parse_json_value(args.thumbnail_assets)
        custom_fields = parse_json_value(args.custom_fields)
    except json.JSONDecodeError as exc:
        result = {"success": False, "markdown": "", "errors": [f"failed to parse JSON: {exc.msg}"]}
        sys.stdout.write(json.dumps(result))
        return 1

    if not isinstance(assets, list):
        result = {"success": False, "markdown": "", "errors": ["--assets must be a JSON array"]}
        sys.stdout.write(json.dumps(result))
        return 1
    if not isinstance(thumbnail_assets, list):
        result = {"success": False, "markdown": "", "errors": ["--thumbnail-assets must be a JSON array"]}
        sys.stdout.write(json.dumps(result))
        return 1
    if not isinstance(custom_fields, list):
        result = {"success": False, "markdown": "", "errors": ["--custom-fields must be a JSON array"]}
        sys.stdout.write(json.dumps(result))
        return 1

    markdown = render_assets_markdown(
        args.aem_author_url,
        assets,
        thumbnail_assets,
        args.rules_text,
        custom_fields,
        args.limit,
    )
    sys.stdout.write(json.dumps({"success": True, "markdown": markdown, "errors": []}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())