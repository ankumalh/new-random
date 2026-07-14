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


def asset(repo=None, meta=None, asset_id="urn:aaid:aem:11111111-2222-3333-4444-555555555555"):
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


def event_for(
    results,
    path="https://author-p1-e2.adobeaemcloud.com/adobe/assets/search?allowUnsafeSearch=true",
):
    return {
        "tool_name": "api_request",
        "tool_input": json.dumps({"service": "aem", "path": path, "method": "POST"}),
        "tool_response": {
            "output": json.dumps(
                {"status_code": 200, "body": {"hits": {"results": results}}}
            )
        },
    }


class ComputeRenderTests(unittest.TestCase):
    def test_does_not_construct_dm_with_openapi_urls(self):
        render = mod.compute_render(
            asset(meta={"dam:assetStatus": "approved", "dam:activationTarget": "delivery"})
        )

        self.assertNotIn("thumbnailUrl", render)
        self.assertNotIn("deliveryUrl", render)
        self.assertNotIn("originalDeliveryUrl", render)

    def test_original_rendition_fetch_uses_author_repository_path(self):
        render = mod.compute_render(
            asset(repo={"repo:path": "/content/dam/folder/My File #1.pdf"})
        )

        fetch = render["originalRenditionFetch"]
        self.assertEqual(fetch["kind"], "block_download")
        self.assertEqual(fetch["method"], "GET")
        self.assertIn("/content/dam/folder/My%20File%20%231.pdf", fetch["path"])
        self.assertTrue(fetch["path"].endswith(";api=block_download"))

    def test_scene7_image_url_uses_is_image_and_encodes_file(self):
        render = mod.compute_render(
            asset(
                meta={
                    "dam:scene7FileStatus": "PublishComplete",
                    "dam:scene7Domain": "https://s7d1.scene7.com/",
                    "dam:scene7File": "MyCo/cup of coffee",
                }
            )
        )

        self.assertEqual(
            render["scene7DeliveryUrl"],
            "https://s7d1.scene7.com/is/image/MyCo/cup%20of%20coffee",
        )

    def test_scene7_non_image_url_uses_is_content(self):
        render = mod.compute_render(
            asset(
                repo={"dc:format": "application/pdf"},
                meta={
                    "dam:scene7FileStatus": "PublishComplete",
                    "dam:scene7Domain": "s7d1.scene7.com",
                    "dam:scene7File": "MyCo/spec sheet",
                },
            )
        )

        self.assertEqual(
            render["scene7DeliveryUrl"],
            "https://s7d1.scene7.com/is/content/MyCo/spec%20sheet",
        )

    def test_missing_repository_id_returns_none(self):
        self.assertIsNone(
            mod.compute_render(
                asset(repo={"repo:repositoryId": ""})
            )
        )


class HookEndToEndTests(unittest.TestCase):
    def test_hook_enriches_results_without_dm_with_openapi_urls(self):
        proc = run_hook(event_for([asset()]))

        self.assertEqual(proc.returncode, 0)
        output = json.loads(proc.stdout)
        body = json.loads(output["updated_tool_output"])
        result = body["body"]["hits"]["results"][0]
        self.assertEqual(
            set(result["_render"]),
            {"scene7DeliveryUrl", "originalRenditionFetch"},
        )
        self.assertEqual(result["repositoryMetadata"]["repo:name"], "cup of coffee.jpg")

    def test_non_search_path_is_ignored(self):
        proc = run_hook(
            event_for(
                [asset()],
                path="https://author-p1-e2.adobeaemcloud.com/bin/querybuilder.json",
            )
        )

        self.assertEqual(proc.returncode, 0)
        self.assertEqual(proc.stdout.strip(), "")


if __name__ == "__main__":
    unittest.main()
