import importlib.util
import io
import json
import threading
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from urllib.parse import urlparse


PLUGIN_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = PLUGIN_ROOT / "skills/discovery/scripts/thumbnail_resolver.py"
ASSET_ID_A = "urn:aaid:aem:11111111-2222-3333-4444-555555555555"
ASSET_ID_B = "urn:aaid:aem:aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"


def load_module(api_request=None):
    spec = importlib.util.spec_from_file_location("thumbnail_resolver_test", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    if api_request is not None:
        module.api_request = api_request
    spec.loader.exec_module(module)
    return module


def metadata_response(asset_id=ASSET_ID_A, mime_type="image/jpeg"):
    return {
        "executed": True,
        "status_code": 200,
        "error": None,
        "body": {
            "assetId": asset_id,
            "repositoryMetadata": {"dc:format": mime_type},
            "assetMetadata": {"dam:assetStatus": "approved"},
        },
    }


def author_response(href="https://blob.example.com/thumbnail?sas=1"):
    return {
        "executed": True,
        "status_code": 200,
        "error": None,
        "body": {"href": href},
    }


class ThumbnailResolverTests(unittest.TestCase):
    def test_builds_delivery_metadata_url_from_author_url(self):
        module = load_module()

        url = module.build_delivery_metadata_url(
            "https://author-p102255-e237034-cmstg.adobeaemcloud.com/",
            ASSET_ID_A,
        )

        self.assertEqual(
            url,
            "https://delivery-p102255-e237034-cmstg.adobeaemcloud.com"
            f"/adobe/assets/{ASSET_ID_A}/metadata",
        )

    def test_prepends_asset_urn_for_bare_id(self):
        calls = []
        bare_asset_id = ASSET_ID_A.removeprefix("urn:aaid:aem:")

        def fake_api_request(service, path, method):
            calls.append(path)
            return metadata_response()

        module = load_module(fake_api_request)
        result = module.resolve_thumbnails(
            "https://author-p1-e2.adobeaemcloud.com",
            [["/content/dam/a.jpg", bare_asset_id]],
        )

        self.assertTrue(result["success"])
        self.assertTrue(calls[0].endswith(f"/{ASSET_ID_A}/metadata"))
        self.assertIn(f"/{ASSET_ID_A}/as/a.avif", result["assets"][0]["deliveryUrl"])

    def test_rejects_non_aem_or_non_author_host(self):
        module = load_module()

        with self.assertRaisesRegex(ValueError, "must use adobeaemcloud.com"):
            module.delivery_base_url("https://example.com")
        with self.assertRaisesRegex(ValueError, "must start with author-"):
            module.delivery_base_url(
                "https://delivery-p1-e2.adobeaemcloud.com"
            )

    def test_builds_encoded_author_thumbnail_path(self):
        module = load_module()

        path = module.build_thumbnail_fetch_path(
            "https://author.example.com/",
            "/content/dam/folder/My File #1.pdf",
        )

        parsed = urlparse(path)
        self.assertEqual(parsed.scheme, "https")
        self.assertEqual(parsed.netloc, "author.example.com")
        self.assertIn("/content/dam/folder/My%20File%20%231.pdf", parsed.path)
        self.assertEqual(parsed.params, "api=block_download")

    def test_delivery_metadata_success_builds_image_thumbnail_and_url(self):
        calls = []

        def fake_api_request(service, path, method):
            calls.append((service, path, method))
            return metadata_response()

        module = load_module(fake_api_request)
        result = module.resolve_thumbnails(
            "https://author-p1-e2.adobeaemcloud.com",
            [["/content/dam/cup of coffee.jpg", ASSET_ID_A]],
        )

        self.assertTrue(result["success"])
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0][0], "aem_delivery")
        self.assertEqual(calls[0][2], "GET")
        self.assertTrue(calls[0][1].endswith(f"/{ASSET_ID_A}/metadata"))
        self.assertEqual(
            result["assets"],
            [
                {
                    "path": "/content/dam/cup of coffee.jpg",
                    "thumbnailUrl": "https://delivery-p1-e2.adobeaemcloud.com/adobe/assets/"
                    f"{ASSET_ID_A}/as/cup_of_coffee.avif?width=240",
                    "deliveryUrl": "https://delivery-p1-e2.adobeaemcloud.com/adobe/assets/"
                    f"{ASSET_ID_A}/as/cup_of_coffee.avif",
                    "originalDeliveryUrl": None,
                }
            ],
        )
        self.assertEqual(result["errors"], [])

    def test_accepts_string_json_metadata_response(self):
        def fake_api_request(service, path, method):
            return json.dumps(metadata_response())

        module = load_module(fake_api_request)
        result = module.resolve_thumbnails(
            "author-p1-e2.adobeaemcloud.com",
            [["/content/dam/a.jpg", ASSET_ID_A]],
        )

        self.assertTrue(result["success"])
        self.assertEqual(len(result["assets"]), 1)
        self.assertTrue(result["assets"][0]["deliveryUrl"].endswith("/as/a.avif"))
        self.assertIsNone(result["assets"][0]["originalDeliveryUrl"])

    def test_delivery_metadata_success_builds_video_poster_and_play_url(self):
        def fake_api_request(service, path, method):
            return metadata_response(mime_type="video/mp4")

        module = load_module(fake_api_request)
        result = module.resolve_thumbnails(
            "https://author-p1-e2.adobeaemcloud.com",
            [["/content/dam/promo clip.mp4", ASSET_ID_A]],
        )

        self.assertTrue(result["assets"][0]["thumbnailUrl"].endswith("/as/promo_clip.avif?width=240"))
        self.assertTrue(result["assets"][0]["deliveryUrl"].endswith("/play"))
        self.assertIsNone(result["assets"][0]["originalDeliveryUrl"])

    def test_non_image_delivery_uses_author_thumbnail_and_returns_original_url(self):
        calls = []

        def fake_api_request(service, path, method):
            calls.append((service, path, method))
            if path.endswith("/metadata"):
                return metadata_response(mime_type="application/pdf")
            return author_response()

        module = load_module(fake_api_request)
        result = module.resolve_thumbnails(
            "https://author-p1-e2.adobeaemcloud.com",
            [["/content/dam/spec sheet.pdf", ASSET_ID_A]],
        )

        self.assertTrue(result["success"])
        self.assertEqual(len(calls), 2)
        self.assertEqual([call[0] for call in calls], ["aem_delivery", "aem"])
        self.assertEqual(
            result["assets"],
            [
                {
                    "path": "/content/dam/spec sheet.pdf",
                    "thumbnailUrl": "https://blob.example.com/thumbnail?sas=1",
                    "deliveryUrl": None,
                    "originalDeliveryUrl": "https://delivery-p1-e2.adobeaemcloud.com/adobe/assets/"
                    f"{ASSET_ID_A}/original/as/spec%20sheet.pdf",
                }
            ],
        )

    def test_metadata_404_falls_back_to_author_thumbnail(self):
        calls = []

        def fake_api_request(service, path, method):
            calls.append((service, path, method))
            if path.endswith("/metadata"):
                return {"executed": True, "status_code": 404, "error": "not found", "body": {}}
            return author_response()

        module = load_module(fake_api_request)
        result = module.resolve_thumbnails(
            "https://author-p1-e2.adobeaemcloud.com",
            [["/content/dam/a.jpg", ASSET_ID_A]],
        )

        self.assertTrue(result["success"])
        self.assertEqual(len(calls), 2)
        self.assertEqual([call[0] for call in calls], ["aem_delivery", "aem"])
        self.assertEqual(
            result["assets"],
            [
                {
                    "path": "/content/dam/a.jpg",
                    "thumbnailUrl": "https://blob.example.com/thumbnail?sas=1",
                    "deliveryUrl": None,
                    "originalDeliveryUrl": None,
                }
            ],
        )

    def test_mismatched_metadata_asset_id_falls_back(self):
        def fake_api_request(service, path, method):
            if path.endswith("/metadata"):
                return metadata_response(asset_id=ASSET_ID_B)
            return author_response()

        module = load_module(fake_api_request)
        result = module.resolve_thumbnails(
            "https://author-p1-e2.adobeaemcloud.com",
            [["/content/dam/a.jpg", ASSET_ID_A]],
        )

        self.assertTrue(result["success"])
        self.assertEqual(
            result["assets"],
            [
                {
                    "path": "/content/dam/a.jpg",
                    "thumbnailUrl": "https://blob.example.com/thumbnail?sas=1",
                    "deliveryUrl": None,
                    "originalDeliveryUrl": None,
                }
            ],
        )

    def test_reports_failure_when_metadata_and_author_fallback_fail(self):
        def fake_api_request(service, path, method):
            if path.endswith("/metadata"):
                return {"executed": True, "status_code": 503, "error": "delivery unavailable"}
            return {"executed": True, "status_code": 503, "error": "author unavailable"}

        module = load_module(fake_api_request)
        result = module.resolve_thumbnails(
            "https://author-p1-e2.adobeaemcloud.com",
            [["/content/dam/a.jpg", ASSET_ID_A]],
        )

        self.assertFalse(result["success"])
        self.assertEqual(
            result["assets"],
            [
                {
                    "path": "/content/dam/a.jpg",
                    "thumbnailUrl": None,
                    "deliveryUrl": None,
                    "originalDeliveryUrl": None,
                }
            ],
        )
        self.assertEqual(result["errors"], [["/content/dam/a.jpg", "author unavailable"]])

    def test_resolves_multiple_assets_in_parallel(self):
        barrier = threading.Barrier(2)

        def fake_api_request(service, path, method):
            try:
                barrier.wait(timeout=1.0)
            except threading.BrokenBarrierError:
                return {"status_code": 599, "error": "not parallel"}
            asset_id = ASSET_ID_A if ASSET_ID_A in path else ASSET_ID_B
            return metadata_response(asset_id=asset_id)

        module = load_module(fake_api_request)
        result = module.resolve_thumbnails(
            "https://author-p1-e2.adobeaemcloud.com",
            [["/content/dam/a.jpg", ASSET_ID_A], ["/content/dam/b.jpg", ASSET_ID_B]],
        )

        self.assertTrue(result["success"])
        self.assertEqual(len(result["assets"]), 2)

    def test_limit_defaults_to_ten(self):
        calls = []

        def fake_api_request(service, path, method):
            calls.append(path)
            return metadata_response()

        module = load_module(fake_api_request)
        assets = [[f"/content/dam/{index}.jpg", ASSET_ID_A] for index in range(12)]
        result = module.resolve_thumbnails("https://author-p1-e2.adobeaemcloud.com", assets)

        self.assertEqual(len(calls), 10)
        self.assertEqual(len(result["assets"]), 10)

    def test_invalid_pairs_paths_and_asset_ids_do_not_call_api(self):
        calls = []

        def fake_api_request(service, path, method):
            calls.append(path)

        module = load_module(fake_api_request)
        result = module.resolve_thumbnails(
            "https://author-p1-e2.adobeaemcloud.com",
            [["", ASSET_ID_A], ["/content/dam/a.jpg", ""], ["only-one"]],
        )

        self.assertFalse(result["success"])
        self.assertEqual(calls, [])
        self.assertEqual(len(result["errors"]), 3)

    def test_main_prints_json_and_returns_zero_on_success(self):
        def fake_api_request(service, path, method):
            return metadata_response()

        module = load_module(fake_api_request)
        output = io.StringIO()
        with redirect_stdout(output):
            exit_code = module.main(
                [
                    "https://author-p1-e2.adobeaemcloud.com",
                    "--assets",
                    json.dumps([["/content/dam/a.jpg", ASSET_ID_A]]),
                ]
            )

        self.assertEqual(exit_code, 0)
        self.assertTrue(json.loads(output.getvalue())["success"])

    def test_main_returns_one_for_invalid_json(self):
        module = load_module()
        output = io.StringIO()
        with redirect_stdout(output):
            exit_code = module.main(
                ["https://author-p1-e2.adobeaemcloud.com", "--assets", "not-json"]
            )

        self.assertEqual(exit_code, 1)
        self.assertFalse(json.loads(output.getvalue())["success"])

    def test_main_returns_one_for_invalid_author_origin(self):
        module = load_module()
        output = io.StringIO()
        with redirect_stdout(output):
            exit_code = module.main(
                ["https://example.com", "--assets", "[]"]
            )

        self.assertEqual(exit_code, 1)
        self.assertFalse(json.loads(output.getvalue())["success"])

    def test_main_returns_zero_and_preserves_json_for_per_asset_failures(self):
        def fake_api_request(service, path, method):
            if path.endswith("/metadata"):
                return {
                    "executed": True,
                    "status_code": 404,
                    "error": "delivery unavailable",
                }
            return {
                "executed": True,
                "status_code": 503,
                "error": "author unavailable",
            }

        module = load_module(fake_api_request)
        output = io.StringIO()
        with redirect_stdout(output):
            exit_code = module.main(
                [
                    "https://author-p1-e2.adobeaemcloud.com",
                    "--assets",
                    json.dumps([["/content/dam/a.jpg", ASSET_ID_A]]),
                ]
            )

        result = json.loads(output.getvalue())
        self.assertEqual(exit_code, 0)
        self.assertFalse(result["success"])
        self.assertEqual(
            result["errors"],
            [["/content/dam/a.jpg", "author unavailable"]],
        )
        self.assertEqual(
            result["assets"],
            [
                {
                    "path": "/content/dam/a.jpg",
                    "thumbnailUrl": None,
                    "deliveryUrl": None,
                    "originalDeliveryUrl": None,
                }
            ],
        )


if __name__ == "__main__":
    unittest.main()
