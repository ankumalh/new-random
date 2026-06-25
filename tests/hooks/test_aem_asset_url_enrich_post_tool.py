import importlib.util
import json
import subprocess
import sys
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = (
    REPO_ROOT
    / "plugins/practitioner/discovery/hooks/scripts/aem_asset_url_enrich_post_tool.py"
)

_spec = importlib.util.spec_from_file_location("aem_asset_url_enrich", SCRIPT)
mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mod)


def run_hook(payload):
    return subprocess.run(
        [sys.executable, str(SCRIPT)],
        input=json.dumps(payload),
        text=True,
        capture_output=True,
        check=False,
    )


def asset(repo=None, meta=None, asset_id="urn:aaid:aem:1111-2222"):
    return {
        "assetId": asset_id,
        "repositoryMetadata": {
            "repo:repositoryId": "https://author-p1-e2.adobeaemcloud.com",
            "repo:path": "/content/dam/photos/cup of coffee.jpg",
            "repo:name": "cup of coffee.jpg",
            "dc:format": "image/jpeg",
            **(repo or {}),
        },
        "assetMetadata": meta or {},
    }


def event_for(results, path="https://author-p1-e2.adobeaemcloud.com/adobe/assets/search?allowUnsafeSearch=true"):
    return {
        "tool_name": "api_request",
        "tool_input": json.dumps({"service": "aem", "path": path, "method": "POST"}),
        "tool_response": {
            "output": json.dumps({"status_code": 200, "body": {"hits": {"results": results}}})
        },
    }


class ComputeRenderTests(unittest.TestCase):
    def test_approved_delivery_image_builds_avif_thumbnail_no_double_scheme(self):
        r = mod.compute_render(
            asset(meta={"dam:assetStatus": "approved", "dam:activationTarget": "delivery"})
        )
        self.assertEqual(
            r["thumbnailUrl"],
            "https://delivery-p1-e2.adobeaemcloud.com/adobe/assets/"
            "urn:aaid:aem:1111-2222/as/cup_of_coffee.avif?width=240",
        )
        self.assertTrue(r["deliveryUrl"].endswith("/as/cup_of_coffee.avif"))
        self.assertNotIn("https://https://", r["thumbnailUrl"])

    def test_delivery_image_name_path_segment_is_url_encoded(self):
        r = mod.compute_render(
            asset(
                repo={"repo:name": "cup of coffee (v2)&final.jpg"},
                meta={"dam:assetStatus": "approved", "dam:activationTarget": "delivery"},
            )
        )

        self.assertIn("/as/cup_of_coffee_%28v2%29%26final.avif", r["thumbnailUrl"])
        self.assertNotIn("(", r["thumbnailUrl"])
        self.assertNotIn(")", r["thumbnailUrl"])
        self.assertNotIn("&final", r["thumbnailUrl"])

    def test_bare_repository_id_without_scheme(self):
        r = mod.compute_render(
            asset(
                repo={"repo:repositoryId": "author-p1-e2.adobeaemcloud.com"},
                meta={"dam:assetStatus": "approved", "dam:activationTarget": "delivery"},
            )
        )
        self.assertTrue(
            r["thumbnailUrl"].startswith("https://delivery-p1-e2.adobeaemcloud.com/")
        )

    def test_approved_video_gets_poster_and_play_delivery(self):
        r = mod.compute_render(
            asset(
                repo={"dc:format": "video/mp4", "repo:name": "promo clip.mp4"},
                meta={"dam:assetStatus": "approved", "dam:activationTarget": "delivery"},
            )
        )
        self.assertTrue(r["deliveryUrl"].endswith("/play"))
        self.assertTrue(r["thumbnailUrl"].endswith("/as/promo_clip.avif?width=240"))

    def test_approved_non_image_video_gets_original_delivery(self):
        r = mod.compute_render(
            asset(
                repo={"dc:format": "application/pdf", "repo:name": "spec.pdf"},
                meta={"dam:assetStatus": "approved", "dam:activationTarget": "delivery"},
            )
        )
        self.assertIsNone(r["thumbnailUrl"])
        self.assertTrue(r["originalDeliveryUrl"].endswith("/original/as/spec.pdf"))

    def test_original_delivery_file_name_is_url_encoded(self):
        r = mod.compute_render(
            asset(
                repo={"dc:format": "application/pdf", "repo:name": "terms (final)&legal.pdf"},
                meta={"dam:assetStatus": "approved", "dam:activationTarget": "delivery"},
            )
        )

        self.assertTrue(
            r["originalDeliveryUrl"].endswith("/original/as/terms%20%28final%29%26legal.pdf")
        )
        self.assertNotIn("(", r["originalDeliveryUrl"])
        self.assertNotIn(")", r["originalDeliveryUrl"])
        self.assertNotIn("&legal", r["originalDeliveryUrl"])

    def test_scene7_image_url_uses_is_image_and_encodes_file(self):
        r = mod.compute_render(
            asset(
                meta={
                    "dam:scene7FileStatus": "PublishComplete",
                    "dam:scene7Domain": "https://s7d1.scene7.com/",
                    "dam:scene7File": "MyCo/cup of coffee",
                }
            )
        )
        self.assertEqual(
            r["scene7DeliveryUrl"],
            "https://s7d1.scene7.com/is/image/MyCo/cup%20of%20coffee",
        )

    def test_content_hub_and_unapproved_fall_back_to_block_download(self):
        # Content Hub activation target is no longer dropped: it gets a block_download thumb.
        r = mod.compute_render(
            asset(meta={"dam:assetStatus": "approved", "dam:activationTarget": "contenthub"})
        )
        self.assertIsNone(r["thumbnailUrl"])
        self.assertEqual(r["thumbnailFetch"]["kind"], "block_download")
        self.assertIn(
            "/jcr:content/renditions/cq5dam.thumbnail.319.319.png;api=block_download",
            r["thumbnailFetch"]["path"],
        )
        self.assertNotIn("https://https://", r["thumbnailFetch"]["path"])

    def test_expired_asset_is_not_deliverable(self):
        r = mod.compute_render(
            asset(
                meta={
                    "dam:assetStatus": "approved",
                    "dam:activationTarget": "delivery",
                    "prism:expirationDate": "2000-01-01T00:00:00.000Z",
                }
            )
        )
        self.assertIsNone(r["thumbnailUrl"])
        self.assertIsNone(r["deliveryUrl"])

    def test_missing_identifiers_returns_none(self):
        self.assertIsNone(mod.compute_render({"assetId": "", "repositoryMetadata": {}}))


class HookEndToEndTests(unittest.TestCase):
    def test_hook_enriches_results_in_place(self):
        proc = run_hook(
            event_for(
                [asset(meta={"dam:assetStatus": "approved", "dam:activationTarget": "delivery"})]
            )
        )
        self.assertEqual(proc.returncode, 0)
        out = json.loads(proc.stdout)
        body = json.loads(out["updated_tool_output"])
        result = body["body"]["hits"]["results"][0]
        self.assertIn("_render", result)
        self.assertTrue(result["_render"]["thumbnailUrl"].endswith("?width=240"))
        # original fields preserved
        self.assertEqual(result["repositoryMetadata"]["repo:name"], "cup of coffee.jpg")

    def test_non_search_path_is_ignored(self):
        proc = run_hook(
            event_for([asset()], path="https://author-p1-e2.adobeaemcloud.com/bin/querybuilder.json")
        )
        self.assertEqual(proc.returncode, 0)
        self.assertEqual(proc.stdout.strip(), "")


if __name__ == "__main__":
    unittest.main()
