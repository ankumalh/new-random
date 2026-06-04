import json
import os
import subprocess
import sys
import unittest
import urllib.request
import importlib.util
from pathlib import Path
from urllib.parse import quote


REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS_DIR = REPO_ROOT / "plugins/practitioner/discovery/hooks/scripts"
SCRIPT = (
    SCRIPTS_DIR / "aem_custom_field_match_post_tool.py"
)
UPDATE_SCRIPT = (
    SCRIPTS_DIR / "update_default_schema_properties.py"
)
CONSTANTS_SCRIPT = (
    SCRIPTS_DIR / "aem_default_schema_properties.py"
)
METADATA_APP_REL = "http://ns.adobe.com/adobecloud/rel/metadata/application"


def run_hook(payload):
    return subprocess.run(
        [sys.executable, str(SCRIPT)],
        input=json.dumps(payload),
        text=True,
        capture_output=True,
        check=False,
    )


def event_for(path, response):
    return {
        "tool_name": "api_request",
        "tool_input": json.dumps(
            {
                "service": "aem",
                "path": path,
                "method": "GET",
            }
        ),
        "tool_response": {
            "output": json.dumps(response),
        },
    }


def recommended_field(name, title=None, description=None):
    field = {"repo:name": name, "repo:assetClass": "file"}
    app = {}
    if title is not None:
        app["aem:schemaPropertyTitle"] = title
    if description is not None:
        app["aem:schemaPropertyDescription"] = description
    if app:
        field["_embedded"] = {METADATA_APP_REL: app}
    return field


def custom_property(title, description="", type_="string"):
    prop = {
        "title": title,
        "type": type_,
    }
    if description:
        prop["description"] = description
    return prop


def load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class AemCustomFieldMatchPostToolTests(unittest.TestCase):
    def test_transforms_metadata_schema_response_into_top_fuzzy_matches(self):
        query = quote("usage rights product color expiration")
        payload = event_for(
            "/adobe/repository;resource=metadataschemas"
            "?doc=custom-schema"
            f"&match_query={query}",
            {
                "status_code": 200,
                "error": None,
                "body": {
                    "properties": {
                        "@pfe:usage-right-types": custom_property(
                            "Usage Right Types",
                            "Licensed usage category",
                        ),
                        "pfe:primary-color": custom_property(
                            "Primary Color",
                            "Main product color",
                        ),
                        "pfe:expiration-date": custom_property(
                            "Expiration Date",
                            "Asset expiry",
                        ),
                        "pfe:campaign": custom_property("Campaign", "Campaign name"),
                        "pfe:audience": custom_property("Audience", "Target audience"),
                        "pfe:region": custom_property("Region", "Region"),
                    }
                },
            },
        )

        result = run_hook(payload)

        self.assertEqual(result.returncode, 0, result.stderr)
        outer = json.loads(result.stdout)
        fields = json.loads(outer["updated_tool_output"])
        self.assertLessEqual(len(fields), 6)
        self.assertEqual(fields[0]["jcr_path"], "jcr:content/metadata/pfe:usage-right-types")
        self.assertEqual(fields[0]["fieldLabel"], "Usage Right Types")
        self.assertEqual(fields[0]["metaType"], "text")
        self.assertNotIn("name", fields[0])
        self.assertNotIn("source", fields[0])
        self.assertTrue(
            any(
                field["jcr_path"] == "jcr:content/metadata/pfe:expiration-date"
                for field in fields
            )
        )
        self.assertTrue(
            any(field["metaType"] == "date" for field in fields),
            "date-like fields should be classified as date when matched",
        )

    def test_transforms_searchableproperties_response_with_index_status(self):
        query = quote("summit language color")
        payload = event_for(
            "/adobe/repository;resource=searchableproperties"
            f"?match_query={query}",
            {
                "status_code": 200,
                "error": None,
                "body": {
                    "file": {
                        "properties": {
                            "summitLanguage": {
                                "property": "jcr:content/metadata/pfe:summit-language",
                                "title": "Summit Language",
                                "description": "Language for summit assets",
                                "meta:descriptors": {"search:indexed": False},
                            },
                            "primaryColor": {
                                "property": "jcr:content/metadata/pfe:primary-color",
                                "title": "Primary Color",
                                "description": "Main product color",
                                "meta:descriptors": {"search:indexed": True},
                            },
                            "campaign": {
                                "property": "jcr:content/metadata/pfe:campaign",
                                "title": "Campaign",
                                "description": "Campaign",
                                "meta:descriptors": {"search:indexed": True},
                            },
                        }
                    }
                },
            },
        )

        result = run_hook(payload)

        self.assertEqual(result.returncode, 0, result.stderr)
        outer = json.loads(result.stdout)
        fields = json.loads(outer["updated_tool_output"])
        self.assertEqual(fields[0]["jcr_path"], "jcr:content/metadata/pfe:summit-language")
        self.assertEqual(fields[0]["fieldLabel"], "Summit Language")
        self.assertIs(fields[0]["searchIndexed"], False)
        self.assertTrue(any(field["searchIndexed"] is True for field in fields))

    def test_match_query_is_required_for_matching(self):
        payload = event_for(
            "/adobe/repository;resource=metadataschemas"
            "?doc=custom-schema"
            f"&match_query={quote('campaign')}",
            {
                "status_code": 200,
                "error": None,
                "body": {
                    "properties": {
                        "pfe:campaign": custom_property("Campaign", "Campaign name")
                    }
                },
            },
        )

        result = run_hook(payload)

        self.assertEqual(result.returncode, 0, result.stderr)
        outer = json.loads(result.stdout)
        fields = json.loads(outer["updated_tool_output"])
        self.assertEqual(
            fields[0],
            {
                "jcr_path": "jcr:content/metadata/pfe:campaign",
                "fieldLabel": "Campaign",
                "metaType": "text",
                "fieldDescription": "Campaign name",
            },
        )
        self.assertLessEqual(len(fields), 6)

    def test_field_match_query_still_works_during_migration(self):
        payload = event_for(
            "/adobe/repository;resource=metadataschemas"
            "?doc=custom-schema"
            f"&field_match_query={quote('campaign')}",
            {
                "status_code": 200,
                "error": None,
                "body": {
                    "properties": {
                        "pfe:campaign": custom_property("Campaign", "Campaign name")
                    }
                },
            },
        )

        result = run_hook(payload)

        self.assertEqual(result.returncode, 0, result.stderr)
        outer = json.loads(result.stdout)
        self.assertEqual(json.loads(outer["updated_tool_output"])[0]["fieldLabel"], "Campaign")

    def test_embedded_default_properties_are_used_with_custom_schema(self):
        payload = event_for(
            "/adobe/repository;resource=metadataschemas"
            f"?doc=custom-schema&match_query={quote('campaign name')}",
            {
                "status_code": 200,
                "error": None,
                "body": {"properties": {}},
            },
        )

        result = run_hook(payload)

        self.assertEqual(result.returncode, 0, result.stderr)
        outer = json.loads(result.stdout)
        fields = json.loads(outer["updated_tool_output"])
        self.assertTrue(
            any(
                field["jcr_path"] == "jcr:content/metadata/dsp:campaignName"
                and field["fieldLabel"] == "Campaign Name"
                for field in fields
            ),
            fields,
        )

    def test_custom_schema_wins_when_default_property_name_overlaps(self):
        payload = event_for(
            "/adobe/repository;resource=metadataschemas"
            f"?doc=custom-schema&match_query={quote('campaign name')}",
            {
                "status_code": 200,
                "error": None,
                "body": {
                    "properties": {
                        "dsp:campaignName": custom_property(
                            "Custom Campaign Name",
                            "Customer-specific campaign field",
                        )
                    }
                },
            },
        )

        result = run_hook(payload)

        self.assertEqual(result.returncode, 0, result.stderr)
        outer = json.loads(result.stdout)
        fields = json.loads(outer["updated_tool_output"])
        matching = [
            field
            for field in fields
            if field["jcr_path"] == "jcr:content/metadata/dsp:campaignName"
        ]
        self.assertEqual(len(matching), 1, fields)
        self.assertEqual(matching[0]["fieldLabel"], "Custom Campaign Name")
        self.assertEqual(matching[0]["fieldDescription"], "Customer-specific campaign field")

    def test_default_snapshot_excludes_standard_prefixes(self):
        constants = load_module(CONSTANTS_SCRIPT, "aem_default_schema_properties_test")
        dropped = {"dam", "dc", "tiff", "exif", "pur", "repo", "workfront", "wf"}

        names = [field["name"] for field in constants.DEFAULT_SCHEMA_PROPERTY_FIELDS]

        self.assertIn("dsp:campaignName", names)
        self.assertNotIn("wf:channel", names)
        self.assertTrue(names)
        self.assertFalse(
            any(name.split(":", 1)[0] in dropped for name in names if ":" in name),
            names,
        )

    def test_no_output_when_request_is_not_custom_field_resolution(self):
        payload = event_for(
            "/adobe/repository;resource=metadataschemas?doc=custom-schema",
            {
                "status_code": 200,
                "error": None,
                "body": {"properties": {"pfe:campaign": {"title": "Campaign"}}},
            },
        )

        result = run_hook(payload)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "")

    def test_failed_aem_response_is_propagated_in_updated_tool_output(self):
        response = {
            "status_code": 503,
            "error": "service unavailable",
            "body": {"message": "try later"},
        }
        payload = event_for(
            "/adobe/repository;resource=metadataschemas"
            f"?doc=custom-schema&field_match_query={quote('campaign')}",
            response,
        )

        result = run_hook(payload)

        self.assertEqual(result.returncode, 0, result.stderr)
        outer = json.loads(result.stdout)
        self.assertEqual(json.loads(outer["updated_tool_output"]), response)

    def test_malformed_api_output_returns_normalized_error_json(self):
        payload = {
            "tool_name": "api_request",
            "tool_input": json.dumps(
                {
                    "service": "aem",
                    "path": "/adobe/repository;resource=metadataschemas"
                    f"?doc=custom-schema&field_match_query={quote('campaign')}",
                    "method": "GET",
                }
            ),
            "tool_response": {
                "output": "{not-json",
            },
        }

        result = run_hook(payload)

        self.assertEqual(result.returncode, 0, result.stderr)
        outer = json.loads(result.stdout)
        self.assertEqual(
            json.loads(outer["updated_tool_output"]),
            {
                "error": "Failed to parse api_request output in custom metadata hook",
                "status_code": None,
                "body": None,
            },
        )


class UpdateDefaultSchemaPropertiesTests(unittest.TestCase):
    def test_build_snapshot_module_filters_and_serializes_compact_fields(self):
        updater = load_module(UPDATE_SCRIPT, "update_default_schema_properties_test")
        source = updater.build_snapshot_module(
            {
                "children": [
                    recommended_field("wf:channel", "Channel Name", "Workfront channel"),
                    recommended_field(
                        "searchads:createDate",
                        "Create Date",
                        "Date imported from Search Ads",
                    ),
                    {"repo:name": "downloadCount", "repo:assetClass": "file"},
                ]
            },
            {
                "etag": '"abc123"',
                "last-modified": "Mon, 01 Jun 2026 08:05:14 GMT",
            },
            generated_at="2026-06-04T00:00:00Z",
        )

        namespace = {}
        exec(compile(source, str(CONSTANTS_SCRIPT), "exec"), namespace)

        self.assertEqual(namespace["DEFAULT_SCHEMA_PROPERTIES_ETAG"], '"abc123"')
        self.assertEqual(
            namespace["DEFAULT_SCHEMA_PROPERTIES_LAST_MODIFIED"],
            "Mon, 01 Jun 2026 08:05:14 GMT",
        )
        self.assertEqual(
            namespace["DEFAULT_SCHEMA_PROPERTY_FIELDS"],
            (
                {
                    "name": "searchads:createDate",
                    "title": "Create Date",
                    "description": "Date imported from Search Ads",
                },
                {
                    "name": "downloadCount",
                    "title": "Downloadcount",
                },
            ),
        )


class DefaultSchemaFreshnessTests(unittest.TestCase):
    @unittest.skipUnless(
        os.environ.get("AEM_CHECK_DEFAULT_SCHEMA_FRESHNESS") == "1",
        "set AEM_CHECK_DEFAULT_SCHEMA_FRESHNESS=1 to check Adobe default schema freshness",
    )
    def test_embedded_default_schema_snapshot_matches_adobe_headers(self):
        constants = load_module(CONSTANTS_SCRIPT, "aem_default_schema_properties_freshness")
        request = urllib.request.Request(
            constants.DEFAULT_SCHEMA_PROPERTIES_SOURCE_URL,
            method="HEAD",
        )

        with urllib.request.urlopen(request, timeout=15) as response:
            etag = response.headers.get("ETag")
            last_modified = response.headers.get("Last-Modified")

        self.assertEqual(etag, constants.DEFAULT_SCHEMA_PROPERTIES_ETAG)
        self.assertEqual(last_modified, constants.DEFAULT_SCHEMA_PROPERTIES_LAST_MODIFIED)


if __name__ == "__main__":
    unittest.main()
