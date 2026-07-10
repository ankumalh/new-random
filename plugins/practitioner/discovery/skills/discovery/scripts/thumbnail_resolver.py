#!/usr/bin/env python3
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import sys
from typing import Any
from urllib.parse import quote


THUMBNAIL_RENDITION = "cq5dam.thumbnail.319.319.png"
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


def build_thumbnail_fetch_path(aem_author_url: str, dam_path: str) -> str:
    base_url = normalize_aem_author_url(aem_author_url)
    encoded_path = quote(dam_path, safe="/")
    return (
        f"{base_url}/adobe/repository{encoded_path}"
        f"/jcr:content/renditions/{THUMBNAIL_RENDITION};api=block_download"
    )


def validate_dam_path(path: Any) -> str | None:
    if not isinstance(path, str) or not path.startswith("/content/dam/"):
        return "path must be an absolute DAM path"
    return None


def response_error(response: Any) -> str:
    if isinstance(response, dict):
        error = response.get("error")
        if error:
            return str(error)
        status = response.get("status_code")
        if status and status != 200:
            return f"thumbnail request failed with status {status}"
    return "thumbnail request failed"


def extract_href(response: Any) -> tuple[str | None, str | None]:
    if not isinstance(response, dict):
        return None, "thumbnail response was not an object"

    if response.get("error") or (
        response.get("status_code") is not None and response.get("status_code") != 200
    ):
        return None, response_error(response)

    body = response.get("body", response)
    if not isinstance(body, dict):
        return None, "thumbnail response body was not an object"

    href = body.get("href")
    if not href:
        return None, "thumbnail href missing from response"
    return str(href), None


def is_renderable_image(candidate_url: str) -> bool:
    try:
        raw = api_request(service="aem", path=candidate_url, method="HEAD")  # noqa: F821
        response = parse_json_value(raw)
    except Exception:
        return False

    if not isinstance(response, dict) or response.get("error"):
        return False

    status = response.get("status_code")
    if not isinstance(status, int) or not 200 <= status < 300:
        return False

    headers = response.get("headers")
    if not isinstance(headers, dict):
        return False

    content_type = next(
        (value for key, value in headers.items() if str(key).lower() == "content-type"),
        "",
    )
    return str(content_type).lower().startswith("image/")


def fetch_thumbnail(
    aem_author_url: str,
    dam_path: str,
    candidate_url: str | None = None,
) -> tuple[str, str | None, str | None]:
    if candidate_url and is_renderable_image(candidate_url):
        return dam_path, candidate_url, None

    fetch_path = build_thumbnail_fetch_path(aem_author_url, dam_path)
    try:
        raw = api_request(service="aem", path=fetch_path, method="GET")  # noqa: F821
        response = parse_json_value(raw)
    except json.JSONDecodeError:
        return dam_path, None, "Failed to parse thumbnail response"
    except Exception as exc:
        return dam_path, None, str(exc)

    href, error = extract_href(response)
    return dam_path, href, error


def resolve_thumbnails(
    aem_author_url: str,
    assets: list[Any],
    limit: int = DEFAULT_LIMIT,
) -> dict[str, Any]:
    limited_assets = assets[: max(limit, 0)]
    thumbnails: list[list[str]] = []
    errors: list[list[str]] = []
    fetch_assets: list[tuple[str, str]] = []

    for asset in limited_assets:
        if not isinstance(asset, (list, tuple)) or len(asset) != 2:
            errors.append(["", "asset must be a [path, thumbnailUrl] pair"])
            continue
        path, candidate_url = asset
        error = validate_dam_path(path)
        if error:
            errors.append([str(path or ""), error])
            continue
        if not isinstance(candidate_url, str):
            errors.append([path, "thumbnailUrl must be a string"])
            continue
        fetch_assets.append((path, candidate_url))

    if fetch_assets:
        with ThreadPoolExecutor(max_workers=len(fetch_assets)) as executor:
            futures = [
                executor.submit(
                    fetch_thumbnail,
                    aem_author_url,
                    path,
                    candidate_url,
                )
                for path, candidate_url in fetch_assets
            ]
            for future in futures:
                dam_path, href, error = future.result()
                if href:
                    thumbnails.append([dam_path, href])
                else:
                    errors.append([dam_path, error or "thumbnail request failed"])

    return {
        "success": True,
        "thumbnails": thumbnails,
        "errors": errors,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Resolve AEM asset thumbnail URLs.")
    parser.add_argument("aem_author_url")
    parser.add_argument(
        "--assets",
        required=True,
        help="JSON array of [DAM path, generated thumbnail URL or empty string] pairs",
    )
    parser.add_argument("--limit", type=int, default=DEFAULT_LIMIT)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        assets = parse_json_value(args.assets)
    except json.JSONDecodeError as exc:
        sys.stdout.write(
            json.dumps(
                {
                    "success": False,
                    "thumbnails": [],
                    "errors": [["", f"failed to parse --assets JSON: {exc.msg}"]],
                }
            )
        )
        return 0

    if not isinstance(assets, list):
        result = {
            "success": False,
            "thumbnails": [],
            "errors": [["", "--assets must be a JSON array"]],
        }
    else:
        result = resolve_thumbnails(args.aem_author_url, assets, args.limit)
    sys.stdout.write(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
