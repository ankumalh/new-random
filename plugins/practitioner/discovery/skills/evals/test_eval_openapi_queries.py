import importlib.util
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().with_name("eval_openapi_queries.py")


def load_eval_module():
    spec = importlib.util.spec_from_file_location("eval_openapi_queries", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class EvalOpenApiQueriesTests(unittest.TestCase):
    def setUp(self):
        self.eval_module = load_eval_module()

    def test_extracts_last_successful_search_post_from_nested_tool_calls(self):
        frames = [
            {
                "result": {
                    "artifact": {
                        "parts": [
                            {
                                "data": {
                                    "type": "tool-call",
                                    "toolCallId": "call-1",
                                    "toolName": "api_request",
                                    "status": "completed",
                                    "success": True,
                                    "arguments": {
                                        "method": "POST",
                                        "path": "https://author.example.com/adobe/assets/search",
                                        "body": {
                                            "query": [{"term": {"old": ["value"]}}],
                                            "limit": 1,
                                        },
                                    },
                                }
                            }
                        ]
                    }
                }
            },
            {
                "result": {
                    "artifact": {
                        "parts": [
                            {
                                "data": {
                                    "type": "tool-call",
                                    "toolCallId": "call-2",
                                    "toolName": "api_request",
                                    "status": "completed",
                                    "success": True,
                                    "durationS": 0.58,
                                    "arguments": {
                                        "method": "POST",
                                        "path": "/adobe/assets/search",
                                        "body": "{\"query\":[{\"match\":{\"text\":\"adventure\",\"mode\":\"HYBRID\"}}],\"limit\":5}",
                                    },
                                }
                            }
                        ]
                    }
                }
            },
        ]

        actual = self.eval_module.extract_search_query(frames)
        calls = self.eval_module.extract_tool_calls(frames)

        self.assertEqual(
            actual,
            {
                "query": [{"match": {"text": "adventure", "mode": "HYBRID"}}],
                "limit": 5,
            },
        )
        self.assertEqual(len(calls), 2)
        self.assertEqual(calls[-1]["tool"], "api_request")
        self.assertEqual(calls[-1]["method"], "POST")
        self.assertEqual(calls[-1]["status"], "passed")
        self.assertEqual(calls[-1]["duration_s"], 0.58)
        self.assertIsInstance(calls[-1]["input"], dict)
        self.assertEqual(calls[-1]["input"]["method"], "POST")
        self.assertEqual(calls[-1]["input"]["path"], "/adobe/assets/search")

    def test_extracts_search_post_when_successful_trace_has_no_completed_status(self):
        frames = [
            {
                "result": {
                    "artifact": {
                        "parts": [
                            {
                                "data": {
                                    "type": "tool-call",
                                    "toolCallId": "call-1",
                                    "toolName": "api_request",
                                    "success": True,
                                    "arguments": {
                                        "method": "POST",
                                        "path": "https://author.example.com/adobe/assets/search?allowUnsafeSearch=true",
                                        "body": {
                                            "query": [{"term": {"repositoryMetadata.repo:ancestors": ["/content/dam/agent-test"]}}],
                                            "limit": 10,
                                        },
                                    },
                                }
                            }
                        ]
                    }
                }
            }
        ]

        actual = self.eval_module.extract_search_query(frames)

        self.assertEqual(
            actual,
            {
                "query": [{"term": {"repositoryMetadata.repo:ancestors": ["/content/dam/agent-test"]}}],
                "limit": 10,
            },
        )

    def test_extracts_search_post_from_split_tool_call_lifecycle(self):
        frames = [
            {
                "result": {
                    "artifact": {
                        "parts": [
                            {
                                "data": {
                                    "type": "tool-call",
                                    "toolCallId": "call-1",
                                    "toolName": "api_request",
                                    "arguments": {
                                        "method": "POST",
                                        "path": "https://author.example.com/adobe/assets/search?allowUnsafeSearch=true",
                                        "body": {
                                            "query": [{"match": {"text": "coffee", "mode": "HYBRID"}}],
                                            "limit": 10,
                                            "projectedFields": ["assetId"],
                                        },
                                    },
                                }
                            }
                        ]
                    }
                }
            },
            {
                "result": {
                    "artifact": {
                        "parts": [
                            {
                                "data": {
                                    "type": "tool-call",
                                    "toolCallId": "call-1",
                                    "toolName": "api_request",
                                    "success": True,
                                    "durationS": 0.4,
                                }
                            }
                        ]
                    }
                }
            },
        ]

        actual = self.eval_module.extract_search_query(frames)
        calls = self.eval_module.extract_tool_calls(frames)

        self.assertEqual(
            actual,
            {
                "query": [{"match": {"text": "coffee", "mode": "HYBRID"}}],
                "limit": 10,
                "projectedFields": ["assetId"],
            },
        )
        self.assertEqual(calls[0]["status"], "passed")
        self.assertEqual(calls[0]["method"], "POST")

    def test_compares_query_clauses_without_depending_on_order(self):
        expected = {
            "query": [
                {"term": {"repositoryMetadata.repo:ancestors": ["/content/dam/agent-test"]}},
                {"match": {"text": "adventure", "mode": "HYBRID"}},
            ],
            "limit": 5,
            "projectedFields": {"includes": ["assetId", "repositoryMetadata.repo:path"]},
        }
        actual = {
            "query": [
                {"match": {"mode": "HYBRID", "text": "adventure"}},
                {"term": {"repositoryMetadata.repo:ancestors": ["/content/dam/agent-test"]}},
            ],
            "limit": 5,
            "projectedFields": {"includes": ["repositoryMetadata.repo:path", "assetId"]},
        }

        comparison = self.eval_module.compare_queries(expected, actual)

        self.assertTrue(comparison["overall_pass"])
        self.assertEqual(comparison["query_match"], 1.0)
        self.assertEqual(comparison["projected_fields_match"], 1.0)
        self.assertEqual(len(comparison["matched_clauses"]), 2)
        self.assertEqual(comparison["missing_clauses"], [])
        self.assertEqual(comparison["extra_clauses"], [])

    def test_reports_missing_extra_and_informational_projected_field_score(self):
        expected = {
            "query": [
                {"term": {"repositoryMetadata.repo:ancestors": ["/content/dam/agent-test"]}},
                {"term": {"repositoryMetadata.dc:format": ["image/svg+xml"]}},
            ],
            "limit": 4,
            "projectedFields": {"includes": ["assetId", "repositoryMetadata.repo:path"]},
        }
        actual = {
            "query": [
                {"term": {"repositoryMetadata.repo:ancestors": ["/content/dam/agent-test"]}},
                {"match": {"text": "svg", "mode": "HYBRID"}},
            ],
            "limit": 4,
            "projectedFields": {"includes": ["assetId", "assetMetadata.dc:title"]},
        }

        comparison = self.eval_module.compare_queries(expected, actual)

        self.assertFalse(comparison["overall_pass"])
        self.assertEqual(comparison["query_match"], 0.5)
        self.assertEqual(comparison["projected_fields_match"], 1 / 3)
        self.assertIn("repositoryMetadata.dc:format", comparison["missing_clauses"][0])
        self.assertIn("match", comparison["extra_clauses"][0])

    def test_sort_is_order_dependent_and_gates_pass(self):
        expected = {
            "query": [{"exists": {"assetMetadata.dc:title": True}}],
            "limit": 10,
            "sort": [
                {"field": "repositoryMetadata.repo:modifyDate", "order": "desc"},
                {"field": "repositoryMetadata.repo:name", "order": "asc"},
            ],
        }
        actual = {
            "query": [{"exists": {"assetMetadata.dc:title": True}}],
            "limit": 10,
            "sort": [
                {"field": "repositoryMetadata.repo:name", "order": "asc"},
                {"field": "repositoryMetadata.repo:modifyDate", "order": "desc"},
            ],
        }

        comparison = self.eval_module.compare_queries(expected, actual)

        self.assertFalse(comparison["sort_match"])
        self.assertFalse(comparison["overall_pass"])

    def test_projected_fields_compare_includes_expected_vs_flat_actual(self):
        expected = {
            "query": [],
            "limit": 20,
            "projectedFields": {"includes": ["assetId", "repositoryMetadata.repo:path"]},
        }
        actual = {
            "query": [],
            "limit": 20,
            "projectedFields": ["repositoryMetadata.repo:path", "assetId"],
        }

        comparison = self.eval_module.compare_queries(expected, actual)

        self.assertEqual(comparison["projected_fields_match"], 1.0)

    def test_projected_fields_compare_includes_both_sides(self):
        expected = {
            "query": [],
            "limit": 20,
            "projectedFields": {"includes": ["assetId", "repositoryMetadata.repo:path"]},
        }
        actual = {
            "query": [],
            "limit": 20,
            "projectedFields": {
                "includes": ["repositoryMetadata.repo:path", "assetId"],
            },
        }

        comparison = self.eval_module.compare_queries(expected, actual)

        self.assertEqual(comparison["projected_fields_match"], 1.0)

    def test_extracts_final_task_state_from_last_task_payload(self):
        frames = [
            {"result": {"kind": "task", "status": {"state": "working"}}},
            {
                "result": {
                    "artifact": {
                        "parts": [
                            {
                                "data": {
                                    "kind": "task",
                                    "status": {"state": "completed"},
                                }
                            }
                        ]
                    }
                }
            },
        ]

        self.assertEqual(self.eval_module.extract_task_state(frames), "completed")

    def test_sse_parser_stops_after_terminal_task_event(self):
        class FakeResponse:
            def __init__(self, lines):
                self.lines = list(lines)

            def readline(self):
                if not self.lines:
                    return b""
                return self.lines.pop(0)

        response = FakeResponse(
            [
                b'data: {"result":{"kind":"task","status":{"state":"completed"}}}\n',
                b"\n",
                b'data: {"result":{"late":true}}\n',
                b"\n",
            ]
        )

        frames = list(self.eval_module.parse_sse_stream(response))

        self.assertEqual(len(frames), 1)
        self.assertEqual(frames[0]["result"]["status"]["state"], "completed")


if __name__ == "__main__":
    unittest.main()
