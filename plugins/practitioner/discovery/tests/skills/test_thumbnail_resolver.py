import importlib.util
import io
import json
import sys
import threading
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from urllib.parse import urlparse


PLUGIN_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = PLUGIN_ROOT / "skills/discovery/scripts/thumbnail_resolver.py"


def load_module(api_request=None):
    spec = importlib.util.spec_from_file_location("thumbnail_resolver_test", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    if api_request is not None:
        module.api_request = api_request
    spec.loader.exec_module(module)
    return module


class ThumbnailResolverTests(unittest.TestCase):
    def test_builds_block_download_path_from_author_url_and_dam_path(self):
        module = load_module()

        path = module.build_thumbnail_fetch_path(
            "https://author.example.com/",
            "/content/dam/folder/My File #1.pdf",
        )

        parsed = urlparse(path)
        self.assertEqual(parsed.scheme, "https")
        self.assertEqual(parsed.netloc, "author.example.com")
        self.assertEqual(
            parsed.path,
            "/adobe/repository/content/dam/folder/My%20File%20%231.pdf"
            "/jcr:content/renditions/cq5dam.thumbnail.319.319.png",
        )
        self.assertEqual(parsed.params, "api=block_download")

    def test_builds_block_download_path_from_scheme_less_author_host(self):
        module = load_module()

        path = module.build_thumbnail_fetch_path(
            "author.example.com",
            "/content/dam/folder/file.jpg",
        )

        parsed = urlparse(path)
        self.assertEqual(parsed.scheme, "https")
        self.assertEqual(parsed.netloc, "author.example.com")
        self.assertEqual(
            parsed.path,
            "/adobe/repository/content/dam/folder/file.jpg"
            "/jcr:content/renditions/cq5dam.thumbnail.319.319.png",
        )

    def test_fetches_multiple_paths_in_parallel(self):
        barrier = threading.Barrier(2)

        def fake_api_request(service, path, method):
            self.assertEqual(service, "aem")
            self.assertEqual(method, "GET")
            try:
                barrier.wait(timeout=1.0)
            except threading.BrokenBarrierError:
                return {"status_code": 599, "error": "not parallel", "body": {}}
            return {"status_code": 200, "error": None, "body": {"href": f"{path}?sas=1"}}

        module = load_module(fake_api_request)

        result = module.resolve_thumbnails(
            "https://author.example.com",
            [["/content/dam/a.jpg", ""], ["/content/dam/b.pdf", ""]],
        )

        self.assertTrue(result["success"])
        self.assertEqual(len(result["thumbnails"]), 2)
        self.assertEqual(result["errors"], [])

    def test_accepts_dict_and_string_json_api_responses(self):
        def fake_api_request(service, path, method):
            if "/a.jpg/" in path:
                return {"status_code": 200, "error": None, "body": {"href": "https://blob/a?sas"}}
            return json.dumps(
                {"status_code": 200, "error": None, "body": {"href": "https://blob/b?sas"}}
            )

        module = load_module(fake_api_request)

        result = module.resolve_thumbnails(
            "https://author.example.com",
            [["/content/dam/a.jpg", ""], ["/content/dam/b.jpg", ""]],
        )

        self.assertEqual(
            result["thumbnails"],
            [
                ["/content/dam/a.jpg", "https://blob/a?sas"],
                ["/content/dam/b.jpg", "https://blob/b?sas"],
            ],
        )
        self.assertEqual(result["errors"], [])

    def test_uses_delivery_thumbnail_when_head_returns_image_2xx(self):
        calls = []
        candidate = "https://delivery.example.com/adobe/assets/example/as/image.avif?width=240"

        def fake_api_request(service, path, method):
            calls.append((service, path, method))
            return {
                "status_code": 204,
                "error": None,
                "headers": {"Content-Type": "image/avif"},
            }

        module = load_module(fake_api_request)

        result = module.resolve_thumbnails(
            "https://author.example.com",
            [["/content/dam/image.jpg", candidate]],
        )

        self.assertEqual(calls, [("aem", candidate, "HEAD")])
        self.assertEqual(result["thumbnails"], [["/content/dam/image.jpg", candidate]])
        self.assertEqual(result["errors"], [])

    def test_falls_back_to_block_download_when_delivery_thumbnail_returns_404(self):
        candidate = "https://delivery.example.com/adobe/assets/example/as/image.avif?width=240"
        calls = []

        def fake_api_request(service, path, method):
            calls.append((path, method))
            if method == "HEAD":
                return {
                    "status_code": 404,
                    "error": None,
                    "headers": {"Content-Type": "image/avif"},
                }
            return {
                "status_code": 200,
                "error": None,
                "body": {"href": "https://blob.example.com/thumbnail?sas=1"},
            }

        module = load_module(fake_api_request)

        result = module.resolve_thumbnails(
            "https://author.example.com",
            [["/content/dam/image.jpg", candidate]],
        )

        self.assertEqual(calls[0], (candidate, "HEAD"))
        self.assertIn(";api=block_download", calls[1][0])
        self.assertEqual(calls[1][1], "GET")
        self.assertEqual(
            result["thumbnails"],
            [["/content/dam/image.jpg", "https://blob.example.com/thumbnail?sas=1"]],
        )
        self.assertEqual(result["errors"], [])

    def test_falls_back_when_delivery_thumbnail_is_not_an_image(self):
        candidate = "https://delivery.example.com/adobe/assets/example/as/image.avif?width=240"

        def fake_api_request(service, path, method):
            if method == "HEAD":
                return {
                    "status_code": 200,
                    "error": None,
                    "headers": {"content-type": "text/html; charset=utf-8"},
                }
            return {
                "status_code": 200,
                "error": None,
                "body": {"href": "https://blob.example.com/fallback?sas=1"},
            }

        module = load_module(fake_api_request)

        result = module.resolve_thumbnails(
            "https://author.example.com",
            [["/content/dam/image.jpg", candidate]],
        )

        self.assertEqual(
            result["thumbnails"],
            [["/content/dam/image.jpg", "https://blob.example.com/fallback?sas=1"]],
        )

    def test_records_failed_malformed_and_missing_href_responses(self):
        def fake_api_request(service, path, method):
            if "/a.jpg/" in path:
                return {"status_code": 503, "error": "unavailable", "body": {}}
            if "/b.jpg/" in path:
                return "not json"
            return {"status_code": 200, "error": None, "body": {}}

        module = load_module(fake_api_request)

        result = module.resolve_thumbnails(
            "https://author.example.com",
            [
                ["/content/dam/a.jpg", ""],
                ["/content/dam/b.jpg", ""],
                ["/content/dam/c.jpg", ""],
            ],
        )

        self.assertEqual(result["thumbnails"], [])
        self.assertEqual(
            result["errors"],
            [
                ["/content/dam/a.jpg", "unavailable"],
                ["/content/dam/b.jpg", "Failed to parse thumbnail response"],
                ["/content/dam/c.jpg", "thumbnail href missing from response"],
            ],
        )

    def test_limit_defaults_to_10_and_prevents_extra_fetches(self):
        calls = []

        def fake_api_request(service, path, method):
            calls.append(path)
            return {"status_code": 200, "error": None, "body": {"href": path}}

        module = load_module(fake_api_request)
        assets = [[f"/content/dam/{index}.jpg", ""] for index in range(12)]

        result = module.resolve_thumbnails("https://author.example.com", assets)

        self.assertEqual(len(calls), 10)
        self.assertEqual(len(result["thumbnails"]), 10)
        self.assertEqual(result["thumbnails"][-1][0], "/content/dam/9.jpg")

    def test_invalid_paths_are_returned_as_errors_without_fetching(self):
        calls = []

        def fake_api_request(service, path, method):
            calls.append(path)
            return {"status_code": 200, "error": None, "body": {"href": path}}

        module = load_module(fake_api_request)

        result = module.resolve_thumbnails(
            "https://author.example.com",
            [
                ["", ""],
                ["content/dam/no-leading-slash.jpg", ""],
                ["/content/dam/ok.jpg", ""],
            ],
        )

        self.assertEqual(len(calls), 1)
        self.assertEqual(result["thumbnails"][0][0], "/content/dam/ok.jpg")
        self.assertEqual(
            result["errors"],
            [
                ["", "path must be an absolute DAM path"],
                ["content/dam/no-leading-slash.jpg", "path must be an absolute DAM path"],
            ],
        )

    def test_rejects_null_thumbnail_url_in_asset_pair(self):
        calls = []

        def fake_api_request(service, path, method):
            calls.append((path, method))

        module = load_module(fake_api_request)

        result = module.resolve_thumbnails(
            "https://author.example.com",
            [["/content/dam/image.jpg", None]],
        )

        self.assertEqual(calls, [])
        self.assertEqual(result["thumbnails"], [])
        self.assertEqual(
            result["errors"],
            [["/content/dam/image.jpg", "thumbnailUrl must be a string"]],
        )

    def test_main_prints_json(self):
        def fake_api_request(service, path, method):
            return {"status_code": 200, "error": None, "body": {"href": "https://blob/sas"}}

        module = load_module(fake_api_request)
        output = io.StringIO()

        with redirect_stdout(output):
            exit_code = module.main(
                [
                    "https://author.example.com",
                    "--assets",
                    json.dumps([["/content/dam/a.jpg", ""]]),
                ]
            )

        self.assertEqual(exit_code, 0)
        self.assertEqual(
            json.loads(output.getvalue()),
            {
                "success": True,
                "thumbnails": [["/content/dam/a.jpg", "https://blob/sas"]],
                "errors": [],
            },
        )

    def test_main_accepts_asset_pairs(self):
        candidate = "https://delivery.example.com/adobe/assets/example/as/image.avif?width=240"
        calls = []

        def fake_api_request(service, path, method):
            calls.append((path, method))
            return {
                "status_code": 200,
                "error": None,
                "headers": {"Content-Type": "image/avif"},
            }

        module = load_module(fake_api_request)
        output = io.StringIO()

        with redirect_stdout(output):
            exit_code = module.main(
                [
                    "https://author.example.com",
                    "--assets",
                    json.dumps([["/content/dam/image.jpg", candidate]]),
                ]
            )

        self.assertEqual(exit_code, 0)
        self.assertEqual(calls, [(candidate, "HEAD")])
        self.assertEqual(
            json.loads(output.getvalue())["thumbnails"],
            [["/content/dam/image.jpg", candidate]],
        )


if __name__ == "__main__":
    unittest.main()
