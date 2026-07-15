#!/usr/bin/env python3
"""Compatibility and live smoke test for thumbnail_resolver.py.

The resolver normally receives ``api_request`` from AO Programmatic Tool Calling.
This script injects a read-only stand-in for local testing. With no arguments it
runs an offline metadata/fallback matrix. Live mode accepts the same ``[path,
assetId]`` pairs as the production resolver and uses ``IMS_TOKEN`` only for the
exact author host.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
from pathlib import Path
import sys
from typing import Any, Callable
import urllib.error
import urllib.request
from urllib.parse import urlparse


RESOLVER = Path(__file__).resolve().parents[1] / "skills/discovery/scripts/thumbnail_resolver.py"
ASSET_ID = "urn:aaid:aem:11111111-2222-3333-4444-555555555555"
OTHER_ASSET_ID = "urn:aaid:aem:aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
DEFAULT_TIMEOUT_SECONDS = 20.0


def load_resolver(api_request: Callable[..., Any]):
    spec = importlib.util.spec_from_file_location("thumbnail_resolver_verification", RESOLVER)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load resolver at {RESOLVER}")
    module = importlib.util.module_from_spec(spec)
    module.api_request = api_request
    spec.loader.exec_module(module)
    return module


def response(status_code: int, *, body: Any = None, error: str | None = None) -> dict[str, Any]:
    return {
        "executed": True,
        "status_code": status_code,
        "body": body,
        "error": error,
    }


def metadata(asset_id: str = ASSET_ID, mime_type: str = "image/jpeg") -> dict[str, Any]:
    return response(
        200,
        body={
            "assetId": asset_id,
            "repositoryMetadata": {"dc:format": mime_type},
            "assetMetadata": {"dam:assetStatus": "approved"},
        },
    )


def author_thumbnail() -> dict[str, Any]:
    return response(200, body={"href": "https://blob.example.com/thumb?sas=redacted"})


def run_offline_matrix() -> dict[str, Any]:
    author = "https://author-p1-e2.adobeaemcloud.com"
    path = "/content/dam/example.jpg"

    def delivery_image(service: str, request_path: str, method: str):
        return metadata()

    def delivery_missing(service: str, request_path: str, method: str):
        if request_path.endswith("/metadata"):
            return response(404, error="not found")
        return author_thumbnail()

    def mismatched_metadata(service: str, request_path: str, method: str):
        if request_path.endswith("/metadata"):
            return metadata(asset_id=OTHER_ASSET_ID)
        return author_thumbnail()

    def delivery_pdf(service: str, request_path: str, method: str):
        if request_path.endswith("/metadata"):
            return metadata(mime_type="application/pdf")
        return author_thumbnail()

    cases = [
        ("delivery_image", delivery_image, ["aem_delivery"], True, False, True),
        ("metadata_404", delivery_missing, ["aem_delivery", "aem"], False, False, True),
        (
            "metadata_asset_mismatch",
            mismatched_metadata,
            ["aem_delivery", "aem"],
            False,
            False,
            True,
        ),
        ("non_image_delivery", delivery_pdf, ["aem_delivery", "aem"], False, True, True),
    ]
    reports = []
    for (
        name,
        implementation,
        expected_services,
        has_delivery_url,
        has_original_delivery_url,
        expected_success,
    ) in cases:
        calls = []

        def recording_request(service: str, path: str, method: str):
            calls.append({"service": service, "method": method, "path": path})
            return implementation(service, path, method)

        resolver = load_resolver(recording_request)
        result = resolver.resolve_thumbnails(author, [[path, ASSET_ID]])
        asset = result["assets"][0] if result["assets"] else {}
        passed = (
            result["success"] is expected_success
            and [call["service"] for call in calls] == expected_services
            and bool(asset.get("deliveryUrl")) is has_delivery_url
            and bool(asset.get("originalDeliveryUrl")) is has_original_delivery_url
            and bool(asset.get("thumbnailUrl"))
            and all(call["method"] == "GET" for call in calls)
        )
        reports.append(
            {
                "case": name,
                "passed": passed,
                "services": [call["service"] for call in calls],
                "methods": [call["method"] for call in calls],
                "thumbnail": asset.get("thumbnailUrl"),
                "delivery_url": asset.get("deliveryUrl"),
                "original_delivery_url": asset.get("originalDeliveryUrl"),
                "errors": result["errors"],
            }
        )

    return {
        "success": all(report["passed"] for report in reports),
        "mode": "offline",
        "cases": reports,
    }


class NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class LiveApiRequest:
    """Minimal GET-only api_request stand-in backed by urllib."""

    def __init__(self, author_url: str, token: str, timeout: float) -> None:
        parsed_author = urlparse(author_url)
        if (
            parsed_author.scheme != "https"
            or not parsed_author.hostname
            or parsed_author.username
            or parsed_author.password
            or parsed_author.port not in (None, 443)
            or parsed_author.path not in ("", "/")
            or parsed_author.query
            or parsed_author.fragment
        ):
            raise ValueError("--author-url must be an HTTPS origin without credentials")
        self.author_host = parsed_author.hostname.lower()
        if not self.author_host.endswith(".adobeaemcloud.com"):
            raise ValueError("--author-url must use an adobeaemcloud.com host")
        if not self.author_host.startswith("author-"):
            raise ValueError("--author-url host must start with author-")
        self.delivery_host = f"delivery-{self.author_host.removeprefix('author-')}"
        self.token = token.removeprefix("Bearer ").strip()
        self.timeout = timeout
        self.calls: list[dict[str, Any]] = []
        self.opener = urllib.request.build_opener(NoRedirectHandler())

    def __call__(self, service: str, path: str, method: str) -> dict[str, Any]:
        if method != "GET":
            raise ValueError("live verifier permits only GET requests")
        parsed = urlparse(path)
        if parsed.scheme != "https" or not parsed.hostname:
            raise ValueError("api_request path must be an absolute HTTPS URL")
        host = parsed.hostname.lower()
        if not host.endswith(".adobeaemcloud.com"):
            raise ValueError(f"refusing non-AEM host: {host}")

        if host == self.author_host:
            expected_service = "aem"
            authenticated = True
        elif host == self.delivery_host:
            expected_service = "aem_delivery"
            authenticated = False
        else:
            raise ValueError(f"refusing unrelated AEM host: {host}")
        if service != expected_service:
            raise ValueError(
                f"host {host} requires api_request service {expected_service!r}, got {service!r}"
            )

        headers = {"Accept": "application/json"}
        if authenticated:
            headers["Authorization"] = f"Bearer {self.token}"
        self.calls.append(
            {
                "service": service,
                "method": method,
                "host": host,
                "authenticated": authenticated,
            }
        )

        request = urllib.request.Request(path, headers=headers, method=method)
        try:
            with self.opener.open(request, timeout=self.timeout) as upstream:
                return response(
                    upstream.status,
                    body=parse_body(upstream.read(), upstream.headers.get("content-type", "")),
                )
        except urllib.error.HTTPError as exc:
            return response(
                exc.code,
                body=parse_body(exc.read(), exc.headers.get("content-type", "")),
                error=f"HTTP {exc.code}",
            )
        except urllib.error.URLError as exc:
            return {
                "executed": False,
                "status_code": None,
                "body": None,
                "error": f"network error: {exc.reason}",
            }


def parse_body(raw: bytes, content_type: str) -> Any:
    if not raw:
        return None
    text = raw.decode("utf-8", errors="replace")
    if "json" in content_type.lower():
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            pass
    return text


def parse_assets(value: str) -> list[Any]:
    try:
        assets = json.loads(value)
    except json.JSONDecodeError as exc:
        raise ValueError(f"--assets is not valid JSON: {exc.msg}") from exc
    if not isinstance(assets, list):
        raise ValueError("--assets must be a JSON array")
    return assets


def run_live(args: argparse.Namespace) -> dict[str, Any]:
    token = os.environ.get("IMS_TOKEN", "").strip()
    if not token:
        raise RuntimeError("IMS_TOKEN is required for live mode")
    api_request = LiveApiRequest(args.author_url, token, args.timeout)
    resolver = load_resolver(api_request)
    result = resolver.resolve_thumbnails(args.author_url, parse_assets(args.assets), args.limit)
    return {
        "success": result["success"],
        "mode": "live",
        "result": result,
        "calls": api_request.calls,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--author-url")
    parser.add_argument("--assets", help="JSON array of [DAM path, assetId] pairs")
    parser.add_argument("--limit", type=int, default=10)
    parser.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT_SECONDS)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if bool(args.author_url) != bool(args.assets):
            raise ValueError("provide both --author-url and --assets for live mode")
        report = run_live(args) if args.author_url else run_offline_matrix()
    except (RuntimeError, ValueError) as exc:
        report = {"success": False, "error": str(exc)}
    sys.stdout.write(json.dumps(report, indent=2) + "\n")
    return 0 if report.get("success") else 1


if __name__ == "__main__":
    raise SystemExit(main())
