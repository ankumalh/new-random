import json
import subprocess
import sys
import unittest
from pathlib import Path
from urllib.parse import quote


REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = REPO_ROOT / "plugins/practitioner/discovery/hooks/scripts/aem_tag_match_post_tool.py"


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


class AemTagMatchPostToolTests(unittest.TestCase):
    def test_transforms_querybuilder_hits_into_ranked_json_array_string(self):
        fulltext = quote("holiday~ OR landscape~")
        payload = event_for(
            "/bin/querybuilder.json"
            "?type=cq:Tag"
            "&path=/content/cq:tags"
            "&p.hits=selective"
            "&p.properties=jcr:path+jcr:title"
            "&p.guessTotal=true"
            "&p.limit=500"
            f"&fulltext={fulltext}",
            {
                "status_code": 200,
                "error": None,
                "body": {
                    "hits": [
                        {
                            "jcr:path": "/content/cq:tags/properties/season/holiday",
                            "jcr:title": "Holiday",
                        },
                        {
                            "jcr:path": "/content/cq:tags/properties/orientation/landscape",
                            "jcr:title": "Landscape",
                        },
                        {
                            "jcr:path": "/content/cq:tags/default",
                            "jcr:title": "Default",
                        },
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
                ["Landscape", "properties:orientation/landscape"],
                ["Holiday", "properties:season/holiday"],
            ],
        )

    def test_uses_match_query_when_post_hook_sees_original_tool_input(self):
        payload = event_for(
            "/bin/querybuilder.json"
            "?type=cq:Tag"
            "&path=/content/cq:tags"
            "&p.hits=selective"
            "&p.properties=jcr:path+jcr:title"
            "&p.guessTotal=true"
            "&p.limit=500"
            f"&match_query={quote('holiday landscape')}",
            {
                "status_code": 200,
                "error": None,
                "body": {
                    "hits": [
                        {
                            "jcr:path": "/content/cq:tags/properties/season/holiday",
                            "jcr:title": "Holiday",
                        },
                        {
                            "jcr:path": "/content/cq:tags/properties/orientation/landscape",
                            "jcr:title": "Landscape",
                        },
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
                ["Landscape", "properties:orientation/landscape"],
                ["Holiday", "properties:season/holiday"],
            ],
        )

    def test_no_output_when_request_is_not_a_tag_querybuilder_call(self):
        payload = event_for(
            "/bin/querybuilder.json?type=dam:Asset&path=/content/dam&fulltext=holiday",
            {
                "status_code": 200,
                "error": None,
                "body": {"hits": [{"jcr:path": "/content/dam/example"}]},
            },
        )

        result = run_hook(payload)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "")

    def test_returns_empty_array_string_when_api_request_failed(self):
        payload = event_for(
            "/bin/querybuilder.json?type=cq:Tag&path=/content/cq:tags&fulltext=holiday~",
            {
                "status_code": 500,
                "error": "server error",
                "body": {"hits": [{"jcr:path": "/content/cq:tags/properties/season/holiday"}]},
            },
        )

        result = run_hook(payload)

        self.assertEqual(result.returncode, 0, result.stderr)
        outer = json.loads(result.stdout)
        self.assertEqual(outer, {"updated_tool_output": "[]"})


if __name__ == "__main__":
    unittest.main()
