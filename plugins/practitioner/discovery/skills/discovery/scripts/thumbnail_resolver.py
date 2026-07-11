#!/usr/bin/env python3
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import sys
from typing import Any
from urllib.parse import quote, urlparse
from uuid import UUID


THUMBNAIL_RENDITION = "cq5dam.thumbnail.319.319.png"
DELIVERY_THUMB_WIDTH = 240
DEFAULT_LIMIT = 10


def parse_json_value(value: Any) -> Any:
    if isinstance(value, str):
        return json.loads(value)
    return value


def normalize_aem_author_url(aem_author_url: str) -> str:
    author_url = aem_author_url.strip()
    if author_url and "://" not in author_url:
        author_url = f"https://{author_url}"
    return author_url.rstrip("/")


def delivery_base_url(aem_author_url: str) -> str:
    parsed = urlparse(normalize_aem_author_url(aem_author_url))
    if parsed.scheme != "https" or not parsed.hostname:
        raise ValueError("AEM author URL must be an absolute HTTPS URL")
    if parsed.username or parsed.password or parsed.port not in (None, 443):
        raise ValueError("AEM author URL must not contain credentials or a custom port")
    if parsed.path not in ("", "/") or parsed.query or parsed.fragment:
        raise ValueError("AEM author URL must be an origin without a path, query, or fragment")

    host = parsed.hostname.lower()
    if not host.endswith(".adobeaemcloud.com"):
        raise ValueError("AEM host must use adobeaemcloud.com")
    if not host.startswith("author-"):
        raise ValueError("AEM author host must start with author-")
    host = f"delivery-{host[len('author-') :]}"
    return f"https://{host}"


def normalize_asset_id(asset_id: Any) -> tuple[str | None, str | None]:
    if not isinstance(asset_id, str) or not asset_id.strip():
        return None, "assetId must be a non-empty string"
    value = asset_id.strip()
    uuid_value = value[len("urn:aaid:aem:") :] if value.startswith("urn:aaid:aem:") else value
    try:
        normalized_uuid = str(UUID(uuid_value))
    except (ValueError, AttributeError):
        return None, "assetId must be an AEM UUID or urn:aaid:aem UUID"
    return f"urn:aaid:aem:{normalized_uuid}", None


def build_delivery_metadata_url(aem_author_url: str, asset_id: str) -> str:
    return f"{delivery_base_url(aem_author_url)}/adobe/assets/{asset_id}/metadata"


def build_thumbnail_fetch_path(aem_author_url: str, dam_path: str) -> str:
    base_url = normalize_aem_author_url(aem_author_url)
    encoded_path = quote(dam_path, safe="/")
    return (
        f"{base_url}/adobe/repository{encoded_path}"
        f"/jcr:content/renditions/{THUMBNAIL_RENDITION};api=block_download"
    )


def build_delivery_urls(
    aem_author_url: str,
    dam_path: str,
    asset_id: str,
    mime_type: str,
) -> dict[str, str | None]:
    base = f"{delivery_base_url(aem_author_url)}/adobe/assets/{asset_id}"
    filename = dam_path.rsplit("/", 1)[-1]
    stem = filename.rsplit(".", 1)[0] if "." in filename else filename
    friendly_stem = quote(stem.replace(" ", "_"), safe="")

    if mime_type.startswith("image/"):
        delivery_url = f"{base}/as/{friendly_stem}.avif"
        return {
            "thumbnailUrl": f"{delivery_url}?width={DELIVERY_THUMB_WIDTH}",
            "deliveryUrl": delivery_url,
            "originalDeliveryUrl": None,
        }
    if mime_type.startswith("video/"):
        return {
            "thumbnailUrl": f"{base}/as/{friendly_stem}.avif?width={DELIVERY_THUMB_WIDTH}",
            "deliveryUrl": f"{base}/play",
            "originalDeliveryUrl": None,
        }
    return {
        "thumbnailUrl": None,
        "deliveryUrl": None,
        "originalDeliveryUrl": f"{base}/original/as/{quote(filename, safe='')}",
    }


def validate_dam_path(path: Any) -> str | None:
    if not isinstance(path, str) or not path.startswith("/content/dam/"):
        return "path must be an absolute DAM path"
    if not path.rsplit("/", 1)[-1]:
        return "path must identify a DAM asset"
    return None


def response_error(response: Any, request_name: str) -> str:
    if isinstance(response, dict):
        error = response.get("error")
        if error:
            return str(error)
        status = response.get("status_code")
        if status is not None and status != 200:
            return f"{request_name} failed with status {status}"
    return f"{request_name} failed"


def extract_href(response: Any) -> tuple[str | None, str | None]:
    if not isinstance(response, dict):
        return None, "thumbnail response was not an object"
    if response.get("error") or response.get("status_code") != 200:
        return None, response_error(response, "thumbnail request")

    body = response.get("body", response)
    if not isinstance(body, dict):
        return None, "thumbnail response body was not an object"
    href = body.get("href")
    if not href:
        return None, "thumbnail href missing from response"
    return str(href), None


def extract_delivery_mime_type(
    response: Any,
    expected_asset_id: str,
) -> tuple[str | None, str | None]:
    if not isinstance(response, dict):
        return None, "delivery metadata response was not an object"
    if response.get("error") or response.get("status_code") != 200:
        return None, response_error(response, "delivery metadata request")

    body = response.get("body", response)
    if not isinstance(body, dict):
        return None, "delivery metadata response body was not an object"
    returned_asset_id, asset_id_error = normalize_asset_id(body.get("assetId"))
    if asset_id_error or returned_asset_id != expected_asset_id:
        return None, "delivery metadata assetId did not match the requested asset"

    repository_metadata = body.get("repositoryMetadata")
    if not isinstance(repository_metadata, dict):
        return None, "delivery metadata repositoryMetadata was missing"
    mime_type = repository_metadata.get("dc:format")
    if not isinstance(mime_type, str) or not mime_type:
        return None, "delivery metadata dc:format was missing"
    return mime_type, None


def request_json(path: str) -> tuple[Any | None, str | None]:
    try:
        raw = api_request(service="aem", path=path, method="GET")  # noqa: F821
        return parse_json_value(raw), None
    except json.JSONDecodeError:
        return None, "Failed to parse API response"
    except Exception as exc:
        return None, str(exc)


def resolve_asset(
    aem_author_url: str,
    dam_path: str,
    asset_id: str,
) -> dict[str, Any]:
    metadata_url = build_delivery_metadata_url(aem_author_url, asset_id)
    response, request_error = request_json(metadata_url)
    mime_type, metadata_error = (
        (None, request_error)
        if request_error
        else extract_delivery_mime_type(response, asset_id)
    )

    urls = {
        "thumbnailUrl": None,
        "deliveryUrl": None,
        "originalDeliveryUrl": None,
    }
    fallback_reason = metadata_error
    if mime_type:
        urls = build_delivery_urls(aem_author_url, dam_path, asset_id, mime_type)
        if urls["thumbnailUrl"]:
            return {
                "path": dam_path,
                **urls,
                "thumbnailSource": "delivery",
                "fallbackReason": None,
                "error": None,
            }
        fallback_reason = f"delivery format {mime_type} has no inline thumbnail"

    fallback_path = build_thumbnail_fetch_path(aem_author_url, dam_path)
    fallback_response, fallback_request_error = request_json(fallback_path)
    if fallback_request_error:
        href, fallback_error = None, fallback_request_error
    else:
        href, fallback_error = extract_href(fallback_response)
    return {
        "path": dam_path,
        **urls,
        "thumbnailUrl": href,
        "thumbnailSource": "author" if href else None,
        "fallbackReason": fallback_reason,
        "error": fallback_error,
    }


def resolve_thumbnails(
    aem_author_url: str,
    assets: list[Any],
    limit: int = DEFAULT_LIMIT,
) -> dict[str, Any]:
    limited_assets = assets[: max(limit, 0)]
    errors: list[list[str]] = []
    valid_assets: list[tuple[str, str]] = []

    try:
        delivery_base_url(aem_author_url)
    except ValueError as exc:
        return {
            "success": False,
            "thumbnails": [],
            "deliveryUrls": [],
            "originalDeliveryUrls": [],
            "thumbnailSources": [],
            "fallbacks": [],
            "errors": [["", str(exc)]],
        }

    for asset in limited_assets:
        if not isinstance(asset, (list, tuple)) or len(asset) != 2:
            errors.append(["", "asset must be a [path, assetId] pair"])
            continue
        path, raw_asset_id = asset
        path_error = validate_dam_path(path)
        if path_error:
            errors.append([str(path or ""), path_error])
            continue
        asset_id, asset_id_error = normalize_asset_id(raw_asset_id)
        if asset_id_error or asset_id is None:
            errors.append([path, asset_id_error or "invalid assetId"])
            continue
        valid_assets.append((path, asset_id))

    resolved: list[dict[str, Any]] = []
    if valid_assets:
        with ThreadPoolExecutor(max_workers=len(valid_assets)) as executor:
            futures = [
                executor.submit(resolve_asset, aem_author_url, path, asset_id)
                for path, asset_id in valid_assets
            ]
            resolved = [future.result() for future in futures]

    thumbnails: list[list[str]] = []
    delivery_urls: list[list[str]] = []
    original_delivery_urls: list[list[str]] = []
    sources: list[list[str]] = []
    fallbacks: list[list[str]] = []
    for item in resolved:
        path = item["path"]
        if item["thumbnailUrl"]:
            thumbnails.append([path, item["thumbnailUrl"]])
            sources.append([path, item["thumbnailSource"]])
        if item["deliveryUrl"]:
            delivery_urls.append([path, item["deliveryUrl"]])
        if item["originalDeliveryUrl"]:
            original_delivery_urls.append([path, item["originalDeliveryUrl"]])
        if item["fallbackReason"]:
            fallbacks.append([path, item["fallbackReason"]])
        if item["error"]:
            errors.append([path, item["error"]])

    return {
        "success": not errors,
        "thumbnails": thumbnails,
        "deliveryUrls": delivery_urls,
        "originalDeliveryUrls": original_delivery_urls,
        "thumbnailSources": sources,
        "fallbacks": fallbacks,
        "errors": errors,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Resolve AEM asset delivery and thumbnail URLs."
    )
    parser.add_argument("aem_author_url")
    parser.add_argument(
        "--assets",
        required=True,
        help="JSON array of [DAM path, assetId] pairs",
    )
    parser.add_argument("--limit", type=int, default=DEFAULT_LIMIT)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    exit_code = 0
    try:
        assets = parse_json_value(args.assets)
    except json.JSONDecodeError as exc:
        exit_code = 1
        result = {
            "success": False,
            "thumbnails": [],
            "deliveryUrls": [],
            "originalDeliveryUrls": [],
            "thumbnailSources": [],
            "fallbacks": [],
            "errors": [["", f"failed to parse --assets JSON: {exc.msg}"]],
        }
    else:
        if not isinstance(assets, list):
            exit_code = 1
            result = {
                "success": False,
                "thumbnails": [],
                "deliveryUrls": [],
                "originalDeliveryUrls": [],
                "thumbnailSources": [],
                "fallbacks": [],
                "errors": [["", "--assets must be a JSON array"]],
            }
        else:
            try:
                delivery_base_url(args.aem_author_url)
            except ValueError as exc:
                exit_code = 1
                result = {
                    "success": False,
                    "thumbnails": [],
                    "deliveryUrls": [],
                    "originalDeliveryUrls": [],
                    "thumbnailSources": [],
                    "fallbacks": [],
                    "errors": [["", str(exc)]],
                }
            else:
                result = resolve_thumbnails(args.aem_author_url, assets, args.limit)
    sys.stdout.write(json.dumps(result))
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
