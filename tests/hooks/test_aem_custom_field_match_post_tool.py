import json
import subprocess
import sys
import unittest
from pathlib import Path
from urllib.parse import quote


REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = (
    REPO_ROOT
    / "plugins/practitioner/discovery/hooks/scripts/aem_custom_field_match_post_tool.py"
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


class AemCustomFieldMatchPostToolTests(unittest.TestCase):
    def test_transforms_metadata_schema_response_into_top_fuzzy_matches(self):
        query = quote("usage rights product color expiration")
        payload = event_for(
            "/adobe/repository;resource=metadataschemas"
            "?doc=recommended-properties"
            f"&match_query={query}",
            {
                "status_code": 200,
                "error": None,
                "body": {
                    "children": [
                        recommended_field(
                            "pfe:usage-right-types",
                            "Usage Right Types",
                            "Licensed usage category",
                        ),
                        recommended_field(
                            "pfe:primary-color",
                            "Primary Color",
                            "Main product color",
                        ),
                        recommended_field(
                            "pfe:expiration-date",
                            "Expiration Date",
                            "Asset expiry",
                        ),
                        recommended_field("pfe:campaign", "Campaign", "Campaign name"),
                        recommended_field("pfe:audience", "Audience", "Target audience"),
                        recommended_field("pfe:region", "Region", "Region"),
                    ]
                },
            },
        )

        result = run_hook(payload)

        self.assertEqual(result.returncode, 0, result.stderr)
        outer = json.loads(result.stdout)
        fields = json.loads(outer["updated_tool_output"])
        self.assertLessEqual(len(fields), 5)
        self.assertEqual(fields[0]["jcr_path"], "jcr:content/metadata/pfe:usage-right-types")
        self.assertEqual(fields[0]["fieldLabel"], "Usage Right Types")
        self.assertEqual(fields[0]["metaType"], "text")
        self.assertNotIn("name", fields[0])
        self.assertNotIn("source", fields[0])
        self.assertTrue(
            any(field["jcr_path"] == "jcr:content/metadata/pfe:primary-color" for field in fields)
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
            "?doc=recommended-properties"
            f"&match_query={quote('campaign')}",
            {
                "status_code": 200,
                "error": None,
                "body": {
                    "children": [
                        recommended_field("pfe:campaign", "Campaign", "Campaign name")
                    ]
                },
            },
        )

        result = run_hook(payload)

        self.assertEqual(result.returncode, 0, result.stderr)
        outer = json.loads(result.stdout)
        self.assertEqual(
            json.loads(outer["updated_tool_output"]),
            [
                {
                    "jcr_path": "jcr:content/metadata/pfe:campaign",
                    "fieldLabel": "Campaign",
                    "metaType": "text",
                    "fieldDescription": "Campaign name",
                }
            ],
        )

    def test_field_match_query_still_works_during_migration(self):
        payload = event_for(
            "/adobe/repository;resource=metadataschemas"
            "?doc=recommended-properties"
            f"&field_match_query={quote('campaign')}",
            {
                "status_code": 200,
                "error": None,
                "body": {
                    "children": [
                        recommended_field("pfe:campaign", "Campaign", "Campaign name")
                    ]
                },
            },
        )

        result = run_hook(payload)

        self.assertEqual(result.returncode, 0, result.stderr)
        outer = json.loads(result.stdout)
        self.assertEqual(json.loads(outer["updated_tool_output"])[0]["fieldLabel"], "Campaign")

    def test_drops_wellknown_namespace_prefixes(self):
        payload = event_for(
            "/adobe/repository;resource=metadataschemas"
            f"?doc=recommended-properties&match_query={quote('field')}",
            {
                "status_code": 200,
                "error": None,
                "body": {
                    "children": [
                        recommended_field("dc:title", "Title", "Standard title"),
                        recommended_field("exif:Model", "Camera Model", "Camera model"),
                        recommended_field("repo:name", "Repository Name", "Repository name"),
                        recommended_field("workfront:status", "Status", "Workfront status"),
                        recommended_field("downloadCount", "Download Count", "Usage field"),
                    ]
                },
            },
        )

        result = run_hook(payload)

        self.assertEqual(result.returncode, 0, result.stderr)
        outer = json.loads(result.stdout)
        self.assertEqual(
            json.loads(outer["updated_tool_output"]),
            [
                {
                    "jcr_path": "jcr:content/metadata/downloadCount",
                    "fieldLabel": "Download Count",
                    "metaType": "text",
                    "fieldDescription": "Usage field",
                }
            ],
        )

    def test_optional_embedded_fields_do_not_error(self):
        payload = event_for(
            "/adobe/repository;resource=metadataschemas"
            f"?doc=recommended-properties&match_query={quote('field')}",
            {
                "status_code": 200,
                "error": None,
                "body": {
                    "children": [
                        {"repo:name": "downloadCount", "repo:assetClass": "file"},
                        recommended_field(
                            "searchads:createDate",
                            description="Date imported from Search Ads",
                        ),
                        recommended_field("commerce:skus", "Commerce SKUs"),
                    ]
                },
            },
        )

        result = run_hook(payload)

        self.assertEqual(result.returncode, 0, result.stderr)
        outer = json.loads(result.stdout)
        fields = json.loads(outer["updated_tool_output"])
        self.assertEqual(fields[0]["fieldLabel"], "Downloadcount")
        self.assertNotIn("fieldDescription", fields[0])
        self.assertEqual(fields[1]["fieldLabel"], "Createdate")
        self.assertEqual(fields[1]["fieldDescription"], "Date imported from Search Ads")
        self.assertEqual(fields[2]["fieldLabel"], "Commerce SKUs")
        self.assertNotIn("fieldDescription", fields[2])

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


if __name__ == "__main__":
    unittest.main()
