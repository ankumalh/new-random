import importlib.util
import io
import unittest
from contextlib import redirect_stdout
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

    def test_filter_benchmark_cases_returns_only_requested_eval_id(self):
        cases = [
            {"id": "ADV-A-001"},
            {"id": "COFFEE-EVAL-001"},
            {"id": "ADV-A-002"},
        ]

        filtered = self.eval_module.filter_benchmark_cases(cases, "COFFEE-EVAL-001")

        self.assertEqual(filtered, [{"id": "COFFEE-EVAL-001"}])

    def test_filter_benchmark_cases_raises_for_unknown_eval_id(self):
        cases = [{"id": "ADV-A-001"}]

        with self.assertRaisesRegex(RuntimeError, "No benchmark case found for eval id: MISSING"):
            self.eval_module.filter_benchmark_cases(cases, "MISSING")

    def test_parse_args_accepts_positional_eval_id_and_keeps_default_output(self):
        args = self.eval_module.parse_args(["COFFEE-EVAL-001"])

        self.assertEqual(self.eval_module.resolve_eval_id(args), "COFFEE-EVAL-001")
        self.assertEqual(args.output, self.eval_module.DEFAULT_OUTPUT)
        self.assertEqual(args.output.name, "output.json")

    def test_tee_writer_mirrors_printed_text(self):
        terminal = io.StringIO()
        transcript = io.StringIO()
        writer = self.eval_module.TeeWriter(terminal, transcript)

        print("hello eval", file=writer)

        self.assertEqual(terminal.getvalue(), "hello eval\n")
        self.assertEqual(transcript.getvalue(), "hello eval\n")

    def test_parse_args_keeps_eval_id_flag_support(self):
        args = self.eval_module.parse_args(["--eval-id", "COFFEE-EVAL-001"])

        self.assertEqual(self.eval_module.resolve_eval_id(args), "COFFEE-EVAL-001")

    def test_resolve_eval_id_rejects_conflicting_positional_and_flag_values(self):
        args = self.eval_module.parse_args(["ADV-A-001", "--eval-id", "COFFEE-EVAL-001"])

        with self.assertRaisesRegex(RuntimeError, "Conflicting eval ids"):
            self.eval_module.resolve_eval_id(args)

    def test_print_case_result_includes_ordered_tool_call_input_and_output(self):
        result = {
            "id": "COFFEE-EVAL-001",
            "user_prompt": "get me coffee assets",
            "passed": False,
            "duration_s": 1.2,
            "error": None,
            "comparison": {
                "query_match": 0.0,
                "limit_match": False,
                "sort_match": True,
                "missing_clauses": [],
                "extra_clauses": [],
            },
            "reference_check": {"missing": []},
            "tool_calls": [
                {
                    "tool": "read",
                    "status": "passed",
                    "duration_s": 0.1,
                    "input": {"path": "references/api_specs/assets_search.yaml"},
                    "result": {"ok": True},
                },
                {
                    "tool": "api_request",
                    "method": "POST",
                    "path": "/adobe/assets/search",
                    "status": "failed",
                    "input": {"method": "POST", "path": "/adobe/assets/search"},
                    "error": "bad request",
                },
            ],
        }
        output = io.StringIO()

        with redirect_stdout(output):
            self.eval_module.print_case_result(1, 1, result)

        text = output.getvalue()
        self.assertIn("Tool calls:", text)
        self.assertLess(text.index("1. read"), text.index("2. api_request"))
        self.assertIn("input:", text)
        self.assertIn('"path": "references/api_specs/assets_search.yaml"', text)
        self.assertIn("output:", text)
        self.assertIn('"ok": true', text)
        self.assertIn("error:", text)
        self.assertIn("bad request", text)

    def test_print_case_result_includes_stream_events_when_no_tool_calls(self):
        result = {
            "id": "COFFEE-EVAL-001",
            "user_prompt": "get me coffee assets",
            "passed": False,
            "duration_s": 1.2,
            "error": None,
            "comparison": {
                "query_match": 0.0,
                "limit_match": False,
                "sort_match": True,
                "missing_clauses": [],
                "extra_clauses": [],
            },
            "reference_check": {"missing": []},
            "tool_calls": [],
            "trace_events": [
                {"kind": "status-update", "state": "working", "final": False, "task_id": "123"},
                {
                    "kind": "artifact-update",
                    "artifact_id": "episode-title-updated",
                    "name": "Episode Title Updated",
                    "data": [{"type": "episode-title-updated", "title": "Retrieving coffee assets"}],
                },
                {"kind": "status-update", "state": "failed", "final": True, "task_id": "123"},
            ],
        }
        output = io.StringIO()

        with redirect_stdout(output):
            self.eval_module.print_case_result(1, 1, result)

        text = output.getvalue()
        self.assertIn("Tool calls: <none emitted by stream>", text)
        self.assertIn("Stream events:", text)
        self.assertLess(text.index("1. status-update state=working"), text.index("3. status-update state=failed"))
        self.assertIn("artifact_id=episode-title-updated", text)
        self.assertIn('"title": "Retrieving coffee assets"', text)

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

    def test_extracts_terminal_status_update_over_later_working_task_snapshot(self):
        frames = [
            {
                "result": {
                    "kind": "status-update",
                    "final": True,
                    "status": {"state": "failed"},
                    "taskId": "123",
                }
            },
            {
                "result": {
                    "kind": "task",
                    "id": "123",
                    "status": {"state": "working"},
                }
            },
        ]

        self.assertEqual(self.eval_module.extract_task_state(frames), "failed")

    def test_collect_trace_events_summarizes_status_and_artifact_updates_in_order(self):
        frames = [
            {
                "result": {
                    "kind": "status-update",
                    "final": False,
                    "status": {"state": "working"},
                    "taskId": "123",
                }
            },
            {
                "result": {
                    "kind": "artifact-update",
                    "artifact": {
                        "artifactId": "episode-title-updated",
                        "name": "Episode Title Updated",
                        "parts": [
                            {
                                "kind": "data",
                                "data": {"type": "episode-title-updated", "title": "Retrieving coffee assets"},
                            }
                        ],
                    },
                    "taskId": "123",
                }
            },
        ]

        self.assertEqual(
            self.eval_module.collect_trace_events(frames),
            [
                {"kind": "status-update", "state": "working", "final": False, "task_id": "123"},
                {
                    "kind": "artifact-update",
                    "artifact_id": "episode-title-updated",
                    "name": "Episode Title Updated",
                    "task_id": "123",
                    "data": [{"type": "episode-title-updated", "title": "Retrieving coffee assets"}],
                },
            ],
        )

    def test_reference_check_requires_assets_search_spec_before_asset_post(self):
        tool_calls = [
            {
                "tool": "read",
                "status": "passed",
                "path": "/.ao/skills/discovery/references/assets.md",
                "input": {"path": "/.ao/skills/discovery/references/assets.md"},
            },
            {
                "tool": "api_request",
                "status": "passed",
                "method": "POST",
                "path": "https://author.example.com/adobe/assets/search?allowUnsafeSearch=true",
                "input": {"method": "POST"},
            },
        ]

        check = self.eval_module.validate_required_reference_reads(tool_calls)

        self.assertFalse(check["passed"])
        self.assertEqual(check["missing"], ["references/api_specs/assets_search.yaml"])

    def test_reference_check_passes_when_assets_search_spec_is_read_first(self):
        tool_calls = [
            {
                "tool": "read",
                "status": "passed",
                "path": "/.ao/skills/discovery/references/api_specs/assets_search.yaml",
                "input": {"path": "/.ao/skills/discovery/references/api_specs/assets_search.yaml"},
            },
            {
                "tool": "api_request",
                "status": "passed",
                "method": "POST",
                "path": "https://author.example.com/adobe/assets/search?allowUnsafeSearch=true",
                "input": {"method": "POST"},
            },
        ]

        check = self.eval_module.validate_required_reference_reads(tool_calls)

        self.assertTrue(check["passed"])
        self.assertEqual(check["missing"], [])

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
