import importlib.util
import json
import subprocess
import sys
import unittest
from pathlib import Path


PLUGIN_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = PLUGIN_ROOT / "skills/discovery/scripts/asset_markdown_renderer.py"


def load_module():
    spec = importlib.util.spec_from_file_location("asset_markdown_renderer_test", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def asset(repo=None, meta=None):
    return {
        "assetId": "urn:aaid:aem:11111111-2222-3333-4444-555555555555",
        "repositoryMetadata": {
            "repo:repositoryId": "author-p64403-e609778.adobeaemcloud.com",
            "repo:path": "/content/dam/tccc/marketing/kropla/euro-2016/none/puremoments kropla.zip",
            "repo:name": "puremoments kropla.zip",
            "dc:format": "application/zip",
            "repo:size": 5578421,
            "repo:createDate": "2026-03-20T10:15:00Z",
            "repo:createdBy": "user@example.com",
            "repo:modifyDate": "2026-04-01T12:00:00Z",
            "repo:modifiedBy": "editor@example.com",
            "tiff:imageWidth": 1920,
            "tiff:imageLength": 1080,
            **(repo or {}),
        },
        "assetMetadata": {
            "dc:title": "Pure Moments Kropla",
            "dc:description": "Campaign archive",
            **(meta or {}),
        },
        "_render": {"scene7DeliveryUrl": "https://s7.example.com/is/content/kropla"},
    }


class AssetMarkdownRendererTests(unittest.TestCase):
    def test_touchui_rules_render_author_assetdetails_link(self):
        module = load_module()

        markdown = module.render_assets_markdown(
            "https://author-p64403-e609778.adobeaemcloud.com",
            [asset()],
            rules_text="* Create asset edit/open links using TouchUI",
        )

        self.assertIn(
            "https://author-p64403-e609778.adobeaemcloud.com/assetdetails.html/content/dam/tccc/marketing/kropla/euro-2016/none/puremoments%20kropla.zip",
            markdown,
        )
        self.assertIn(
            "[/content/dam/tccc/marketing/kropla/euro-2016/none/puremoments kropla.zip]",
            markdown,
        )

    def test_default_rules_render_experience_link(self):
        module = load_module()

        markdown = module.render_assets_markdown(
            "https://author-p64403-e609778.adobeaemcloud.com",
            [asset()],
        )

        self.assertIn("https://experience.adobe.com/?repoId=author-p64403-e609778.adobeaemcloud.com", markdown)
        self.assertIn("#/assets/detail/content/dam/tccc/marketing/kropla", markdown)

    def test_renders_thumbnail_urls_common_rows_and_custom_fields(self):
        module = load_module()

        markdown = module.render_assets_markdown(
            "author-p64403-e609778.adobeaemcloud.com",
            [asset(meta={"campaignCode": "EURO-2016"})],
            thumbnail_assets=[
                {
                    "path": "/content/dam/tccc/marketing/kropla/euro-2016/none/puremoments kropla.zip",
                    "thumbnailUrl": "https://blob.example.com/thumb?sas=1",
                    "deliveryUrl": None,
                    "originalDeliveryUrl": "https://delivery.example.com/original.zip",
                }
            ],
            custom_fields=[{"fieldLabel": "Campaign Code", "jcr_path": "campaignCode"}],
        )

        self.assertIn("![Pure Moments Kropla](https://blob.example.com/thumb?sas=1)", markdown)
        self.assertIn("- **Asset Id:** urn:aaid:aem:11111111-2222-3333-4444-555555555555", markdown)
        self.assertIn("- **Format:** application/zip", markdown)
        self.assertIn("- **Size:** 5.3 MB, 1920 x 1080 px", markdown)
        self.assertIn("- **Created:** 2026-03-20 by user@example.com", markdown)
        self.assertIn("- **Modified:** 2026-04-01 by editor@example.com", markdown)
        self.assertIn("- **Description:** Campaign archive", markdown)
        self.assertIn("- **Dynamic Media URL:** [link](https://s7.example.com/is/content/kropla)", markdown)
        self.assertIn("- **Original Delivery URL (DM OpenAPI):** [link](https://delivery.example.com/original.zip)", markdown)
        self.assertIn("- **Campaign Code:** EURO-2016", markdown)

    def test_cli_returns_json_with_markdown(self):
        proc = subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                "author-p64403-e609778.adobeaemcloud.com",
                "--assets",
                json.dumps([asset()]),
                "--rules-text",
                "TouchUI",
            ],
            text=True,
            capture_output=True,
            check=False,
        )

        self.assertEqual(proc.returncode, 0)
        payload = json.loads(proc.stdout)
        self.assertTrue(payload["success"])
        self.assertIn("**1. Pure Moments Kropla**", payload["markdown"])


if __name__ == "__main__":
    unittest.main()