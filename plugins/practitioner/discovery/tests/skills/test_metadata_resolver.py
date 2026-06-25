import importlib.util
import io
import json
import os
import sys
import threading
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse


PLUGIN_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = (
    PLUGIN_ROOT / "skills/discovery/scripts/metadata_resolver.py"
)


def load_module(api_request=None, add_scripts_dir=True):
    spec = importlib.util.spec_from_file_location("metadata_resolver_test", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    scripts_dir = str(SCRIPT.parent)
    if add_scripts_dir and scripts_dir not in sys.path:
        sys.path.insert(0, scripts_dir)
    if add_scripts_dir:
        os.environ.setdefault("AGENT_PLUGIN_ROOT", str(PLUGIN_ROOT))
    if api_request is not None:
        module.api_request = api_request
    spec.loader.exec_module(module)
    return module


class MetadataResolverTests(unittest.TestCase):
    def test_clean_query_removes_noise_and_generic_asset_words(self):
        module = load_module()

        cleaned = module.clean_query(
            "Show me all images in https://author.example.com/ and "
            "/content/dam/brand/logo.png for "
            "88aa48ea-6b05-497a-b5d4-86dd4225cdeb report.pdf campaign assets"
        )

        self.assertEqual(cleaned, "campaign")

    def test_clean_query_falls_back_to_status_when_nothing_specific_survives(self):
        module = load_module()

        self.assertEqual(module.clean_query("show me all the assets"), "status")

    def test_builds_expected_setup_requests_from_same_cleaned_query(self):
        calls = []

        def fake_api_request(service, path, method):
            calls.append({"service": service, "path": path, "method": method})
            if "querybuilder" in path:
                return {
                    "status_code": 200,
                    "error": None,
                    "body": {
                        "hits": [
                            {
                                "jcr:path": "/content/cq:tags/catalog/campaign/summer",
                                "jcr:title": "Summer Campaign",
                            }
                        ]
                    },
                }
            if "metadataschemas" in path:
                return {
                    "status_code": 200,
                    "error": None,
                    "body": {
                        "properties": {
                            "example:campaign": {
                                "title": "Campaign",
                                "description": "Campaign label",
                            }
                        }
                    },
                }
            if "searchableproperties" in path:
                return {
                    "status_code": 200,
                    "error": None,
                    "body": {
                        "file": {
                            "properties": {
                                "campaign": {
                                    "property": "jcr:content/metadata/example:campaign",
                                    "title": "Campaign",
                                    "meta:descriptors": {"search:indexed": True},
                                }
                            }
                        }
                    },
                }
            self.fail(f"unexpected path: {path}")

        module = load_module(fake_api_request)

        result = module.resolve_metadata(
            "https://author.example.com/",
            "show approved campaign images",
        )

        self.assertTrue(result["success"])
        self.assertEqual(result["cleanedQuery"], "approved campaign")
        self.assertNotIn("phrases", result)
        self.assertEqual(len(calls), 3)

        tag_call = next(call for call in calls if "querybuilder" in call["path"])
        self.assertEqual(tag_call["service"], "aem")
        self.assertEqual(tag_call["method"], "GET")
        tag_url = urlparse(tag_call["path"])
        self.assertEqual(tag_url.path, "/bin/querybuilder.json")
        tag_params = parse_qs(tag_url.query)
        self.assertEqual(tag_params["fulltext"], ["approved~ OR campaign~"])
        self.assertNotIn("match_query", tag_params)

        schema_call = next(call for call in calls if "metadataschemas" in call["path"])
        searchable_call = next(
            call for call in calls if "searchableproperties" in call["path"]
        )
        schema_params = parse_qs(urlparse(schema_call["path"]).query)
        searchable_params = parse_qs(urlparse(searchable_call["path"]).query)
        self.assertEqual(schema_params["doc"], ["custom-schema"])
        self.assertNotIn("match_query", schema_params)
        self.assertEqual(searchable_params, {})

    def test_normalizes_scheme_less_author_host_for_setup_requests(self):
        calls = []

        def fake_api_request(service, path, method):
            calls.append(path)
            if "querybuilder" in path:
                return {"status_code": 200, "error": None, "body": {"hits": []}}
            if "metadataschemas" in path:
                return {"status_code": 200, "error": None, "body": {"properties": {}}}
            if "searchableproperties" in path:
                return {"status_code": 200, "error": None, "body": {"file": {}}}
            self.fail(f"unexpected path: {path}")

        module = load_module(fake_api_request)

        result = module.resolve_metadata("author.example.com", "campaign assets")

        self.assertTrue(result["success"])
        self.assertTrue(calls)
        self.assertTrue(
            all(path.startswith("https://author.example.com/") for path in calls)
        )

    def test_setup_requests_run_in_parallel(self):
        barrier = threading.Barrier(3)

        def fake_api_request(service, path, method):
            try:
                barrier.wait(timeout=1.0)
            except threading.BrokenBarrierError:
                return {
                    "status_code": 599,
                    "error": "setup request did not start in parallel",
                    "body": {},
                }
            if "querybuilder" in path:
                return {"status_code": 200, "error": None, "body": {"hits": []}}
            if "metadataschemas" in path:
                return {"status_code": 200, "error": None, "body": {"properties": {}}}
            if "searchableproperties" in path:
                return {"status_code": 200, "error": None, "body": {"file": {}}}
            self.fail(f"unexpected path: {path}")

        module = load_module(fake_api_request)

        result = module.resolve_metadata("https://author.example.com", "campaign assets")

        self.assertEqual(result["errors"], [])

    def test_accepts_hook_transformed_api_results(self):
        def fake_api_request(service, path, method):
            if "querybuilder" in path:
                return [["cofee", "frescopa:images/cofee"]]
            if "metadataschemas" in path:
                return [
                    {
                        "jcr_path": "jcr:content/metadata/example:roasttype",
                        "fieldLabel": "Coffee Roast",
                        "metaType": "tagfield",
                        "fieldDescription": "tag_picker field",
                    }
                ]
            if "searchableproperties" in path:
                return []
            self.fail(f"unexpected path: {path}")

        module = load_module(fake_api_request)

        result = module.resolve_metadata("https://author.example.com", "coffee assets")

        self.assertEqual(result["errors"], [])
        self.assertEqual(result["tags"], [["cofee", "frescopa:images/cofee"]])
        self.assertEqual(
            result["customFields"],
            [
                {
                    "jcr_path": "jcr:content/metadata/example:roasttype",
                    "fieldLabel": "Coffee Roast",
                    "metaType": "tagfield",
                    "fieldDescription": "tag_picker field",
                    "searchIndexed": False,
                }
            ],
        )

    def test_preserves_raw_schema_field_type_and_field_description(self):
        def fake_api_request(service, path, method):
            if "querybuilder" in path:
                return {"status_code": 200, "error": None, "body": {"hits": []}}
            if "metadataschemas" in path:
                return {
                    "status_code": 200,
                    "error": None,
                    "body": {
                        "properties": {
                            "example:productCategory": {
                                "title": "Product Category",
                                "fieldDescription": "tag_picker field",
                                "metaType": "tagfield",
                            }
                        }
                    },
                }
            if "searchableproperties" in path:
                return {"status_code": 200, "error": None, "body": {"file": {}}}
            self.fail(f"unexpected path: {path}")

        module = load_module(fake_api_request)
        module.DEFAULT_SCHEMA_PROPERTY_FIELDS = ()

        result = module.resolve_metadata("https://author.example.com", "product category")

        self.assertEqual(result["errors"], [])
        self.assertEqual(
            result["customFields"],
            [
                {
                    "jcr_path": "jcr:content/metadata/example:productCategory",
                    "fieldLabel": "Product Category",
                    "metaType": "tagfield",
                    "fieldDescription": "tag_picker field",
                    "searchIndexed": False,
                }
            ],
        )

    def test_includes_default_schema_property_fields_in_custom_field_candidates(self):
        def fake_api_request(service, path, method):
            if "querybuilder" in path:
                return {"status_code": 200, "error": None, "body": {"hits": []}}
            if "metadataschemas" in path:
                return {"status_code": 200, "error": None, "body": {"properties": {}}}
            if "searchableproperties" in path:
                return {"status_code": 200, "error": None, "body": {"file": {}}}
            self.fail(f"unexpected path: {path}")

        module = load_module(fake_api_request)
        module.DEFAULT_SCHEMA_PROPERTY_FIELDS = (
            {
                "name": "example:campaignName",
                "title": "Campaign Name",
                "description": "Campaign label",
            },
        )

        result = module.resolve_metadata("https://author.example.com", "campaign name")

        self.assertEqual(result["errors"], [])
        self.assertEqual(
            result["customFields"],
            [
                {
                    "jcr_path": "jcr:content/metadata/example:campaignName",
                    "fieldLabel": "Campaign Name",
                    "metaType": "text",
                    "fieldDescription": "Campaign label",
                    "searchIndexed": False,
                }
            ],
        )

    def test_reports_default_schema_import_failure(self):
        def fake_api_request(service, path, method):
            if "querybuilder" in path:
                return {"status_code": 200, "error": None, "body": {"hits": []}}
            if "metadataschemas" in path:
                return {"status_code": 200, "error": None, "body": {"properties": {}}}
            if "searchableproperties" in path:
                return {"status_code": 200, "error": None, "body": {"file": {}}}
            self.fail(f"unexpected path: {path}")

        scripts_dir = str(SCRIPT.parent)
        hooks_scripts_dir = str(PLUGIN_ROOT / "hooks" / "scripts")
        old_path = list(sys.path)
        old_plugin_root = os.environ.pop("AGENT_PLUGIN_ROOT", None)
        old_schema_module = sys.modules.pop("aem_default_schema_properties", None)
        try:
            sys.path = [
                entry
                for entry in sys.path
                if entry not in {scripts_dir, hooks_scripts_dir}
            ]
            module = load_module(fake_api_request, add_scripts_dir=False)
            result = module.resolve_metadata("https://author.example.com", "campaign name")
        finally:
            sys.path = old_path
            if old_plugin_root is not None:
                os.environ["AGENT_PLUGIN_ROOT"] = old_plugin_root
            if old_schema_module is not None:
                sys.modules["aem_default_schema_properties"] = old_schema_module

        self.assertIn(
            {
                "source": "default_schema_properties",
                "status": None,
                "error": "module not found; check AGENT_PLUGIN_ROOT",
            },
            result["errors"],
        )

    def test_merges_schema_and_searchable_properties_with_search_index_status(self):
        def fake_api_request(service, path, method):
            if "querybuilder" in path:
                return {"status_code": 200, "error": None, "body": {"hits": []}}
            if "metadataschemas" in path:
                return {
                    "status_code": 200,
                    "error": None,
                    "body": {
                        "properties": {
                            "example:campaign": {
                                "title": "Campaign",
                                "description": "Campaign label",
                            },
                            "example:reviewStatus": {
                                "title": "Review Status",
                                "description": "Workflow state",
                            },
                        }
                    },
                }
            if "searchableproperties" in path:
                return {
                    "status_code": 200,
                    "error": None,
                    "body": {
                        "file": {
                            "properties": {
                                "campaignDuplicate": {
                                    "property": "jcr:content/metadata/example:campaign",
                                    "title": "Campaign",
                                    "meta:descriptors": {"search:indexed": True},
                                },
                                "reviewStatus": {
                                    "property": "jcr:content/metadata/example:reviewStatus",
                                    "title": "Review Status",
                                    "meta:descriptors": {"search:indexed": False},
                                },
                            }
                        }
                    },
                }
            self.fail(f"unexpected path: {path}")

        module = load_module(fake_api_request)

        result = module.resolve_metadata("https://author.example.com", "campaign status")

        fields = {
            field["jcr_path"]: field for field in result["customFields"]
        }
        self.assertEqual(len(fields), len(result["customFields"]))
        self.assertEqual(
            fields["jcr:content/metadata/example:campaign"]["fieldLabel"],
            "Campaign",
        )
        self.assertTrue(fields["jcr:content/metadata/example:campaign"]["searchIndexed"])
        self.assertFalse(
            fields["jcr:content/metadata/example:reviewStatus"]["searchIndexed"]
        )
        self.assertNotIn("source", fields["jcr:content/metadata/example:campaign"])
        self.assertNotIn("name", fields["jcr:content/metadata/example:campaign"])

    def test_partial_api_failure_keeps_success_true_with_errors(self):
        def fake_api_request(service, path, method):
            if "querybuilder" in path:
                return {"status_code": 503, "error": "tag service unavailable", "body": {}}
            return {"status_code": 200, "error": None, "body": {"properties": {}}}

        module = load_module(fake_api_request)

        result = module.resolve_metadata("https://author.example.com", "approved")

        self.assertTrue(result["success"])
        self.assertEqual(result["tags"], [])
        self.assertEqual(result["customFields"], [])
        self.assertEqual(len(result["errors"]), 1)
        self.assertEqual(result["errors"][0]["source"], "tags")

    def test_main_prints_json_without_phrases(self):
        captured = {}

        def fake_api_request(service, path, method):
            captured.setdefault("paths", []).append(path)
            return {"status_code": 200, "error": None, "body": {"hits": [], "properties": {}}}

        module = load_module(fake_api_request)

        output = io.StringIO()
        with redirect_stdout(output):
            exit_code = module.main(
                ["https://author.example.com", "--query", "show assets"]
            )

        self.assertEqual(exit_code, 0)
        result = json.loads(output.getvalue())
        self.assertEqual(result["cleanedQuery"], "status")
        self.assertNotIn("phrases", result)


if __name__ == "__main__":
    unittest.main()
