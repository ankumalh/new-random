import importlib.util
import io
import json
import threading
import time
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path


SCRIPT = Path(__file__).resolve().with_name("eval_openapi_queries.py")
EVAL_CASES_DIR = SCRIPT.parent / "cases"


def load_eval_module():
    spec = importlib.util.spec_from_file_location("eval_openapi_queries", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class EvalOpenApiQueriesTests(unittest.TestCase):
    def setUp(self):
        self.eval_module = load_eval_module()

    def test_remove_sandbox_container_removes_stopped_episode_containers(self):
        calls = []

        class Result:
            def __init__(self, stdout="", stderr="", returncode=0):
                self.stdout = stdout
                self.stderr = stderr
                self.returncode = returncode

        def fake_run(cmd, capture_output=False, text=False, timeout=None):
            calls.append(cmd)
            if cmd[:3] == ["docker", "ps", "-aq"]:
                self.assertIn("label=agent-platform.episode-id=episode-1", cmd)
                self.assertIn(f"label={self.eval_module.SANDBOX_LABEL}", cmd)
                return Result(stdout="container-1\n")
            if cmd[:3] == ["docker", "inspect", "--format"]:
                return Result(stdout="/sandbox-name\n")
            if cmd[:3] == ["docker", "rm", "-f"]:
                self.assertEqual(cmd[3:], ["container-1"])
                return Result()
            self.fail(f"unexpected command: {cmd}")

        original_run = self.eval_module.subprocess.run
        self.eval_module.subprocess.run = fake_run
        try:
            self.assertTrue(self.eval_module.remove_sandbox_container("episode-1"))
        finally:
            self.eval_module.subprocess.run = original_run

        self.assertEqual(calls[0][:3], ["docker", "ps", "-aq"])

    def test_reap_stale_sandboxes_removes_old_running_and_non_running_containers(self):
        removed = []

        class Result:
            def __init__(self, stdout="", stderr="", returncode=0):
                self.stdout = stdout
                self.stderr = stderr
                self.returncode = returncode

        def fake_run(cmd, capture_output=False, text=False, timeout=None):
            if cmd[:2] == ["docker", "ps"] and "--format" in cmd:
                self.assertNotIn("-q", cmd)
                self.assertIn(f"label={self.eval_module.SANDBOX_LABEL}", cmd)
                return Result(stdout="old-running\t6 minutes\nfresh-running\t30 seconds\n")
            if cmd[:3] == ["docker", "ps", "-aq"]:
                status_filter = next(part for part in cmd if part.startswith("status="))
                stdout_by_status = {
                    "status=created": "created-container\n",
                    "status=exited": "exited-container\n",
                    "status=dead": "",
                }
                return Result(stdout=stdout_by_status[status_filter])
            if cmd[:3] == ["docker", "rm", "-f"]:
                removed.extend(cmd[3:])
                return Result()
            self.fail(f"unexpected command: {cmd}")

        original_run = self.eval_module.subprocess.run
        self.eval_module.subprocess.run = fake_run
        try:
            count = self.eval_module.reap_stale_sandboxes(max_age_s=300)
        finally:
            self.eval_module.subprocess.run = original_run

        self.assertEqual(count, 3)
        self.assertEqual(
            removed,
            ["old-running", "created-container", "exited-container"],
        )

    def test_extracts_successful_search_post_candidates_from_nested_tool_calls(self):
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

        calls = self.eval_module.extract_tool_calls(frames)
        candidates = self.eval_module.extract_search_query_candidates(calls)

        self.assertEqual(
            [candidate["body"] for candidate in candidates],
            [
                {
                    "query": [{"term": {"old": ["value"]}}],
                    "limit": 1,
                },
                {
                    "query": [{"match": {"text": "adventure", "mode": "HYBRID"}}],
                    "limit": 5,
                },
            ],
        )
        self.assertEqual([candidate["tool_call_index"] for candidate in candidates], [0, 1])
        self.assertEqual(len(calls), 2)
        self.assertEqual(calls[-1]["tool"], "api_request")
        self.assertEqual(calls[-1]["method"], "POST")
        self.assertEqual(calls[-1]["status"], "passed")
        self.assertEqual(calls[-1]["duration_s"], 0.58)
        self.assertIsInstance(calls[-1]["input"], dict)
        self.assertEqual(calls[-1]["input"]["method"], "POST")
        self.assertEqual(calls[-1]["input"]["path"], "/adobe/assets/search")

    def test_selects_best_matching_search_post_instead_of_last_retry(self):
        expected = {
            "query": [
                {"term": {"repositoryMetadata.repo:ancestors": ["/content/dam/frescopa/campaigns"]}},
                {"range": {"repositoryMetadata.repo:createDate": {"gte": "2026-01-01T00:00:00.000Z"}}},
                {"term": {"assetMetadata.dam:status": ["approved"]}},
                {"match": {"text": "video/", "fields": ["repositoryMetadata.dc:format"], "operator": "startsWith"}},
            ],
            "limit": 20,
            "projectedFields": {
                "includes": [
                    "repositoryMetadata.repo:name",
                    "repositoryMetadata.repo:path",
                    "assetMetadata.dc:title",
                    "repositoryMetadata.dc:format",
                ]
            },
        }
        calls = [
            {
                "tool": "api_request",
                "method": "POST",
                "path": "https://author.example.com/adobe/assets/search?allowUnsafeSearch=true",
                "status": "passed",
                "input": {
                    "method": "POST",
                    "path": "https://author.example.com/adobe/assets/search?allowUnsafeSearch=true",
                    "body": json.dumps(expected),
                },
                "result": json.dumps({"status_code": 200, "body": {"hits": {"results": []}}, "error": None}),
            },
            {
                "tool": "api_request",
                "method": "POST",
                "path": "https://author.example.com/adobe/assets/search?allowUnsafeSearch=true",
                "status": "passed",
                "input": {
                    "method": "POST",
                    "path": "https://author.example.com/adobe/assets/search?allowUnsafeSearch=true",
                    "body": json.dumps(
                        {
                            "query": [
                                {"term": {"repositoryMetadata.repo:ancestors": ["/content/dam/frescopa/campaigns"]}},
                                {
                                    "match": {
                                        "text": "video/",
                                        "fields": ["repositoryMetadata.dc:format"],
                                        "operator": "startsWith",
                                    }
                                },
                                {"term": {"assetMetadata.dam:status": ["approved"]}},
                            ],
                            "limit": 20,
                            "projectedFields": expected["projectedFields"],
                        }
                    ),
                },
                "result": json.dumps({"status_code": 200, "body": {"hits": {"results": []}}, "error": None}),
            },
        ]

        selection = self.eval_module.select_best_search_query(expected, calls)

        self.assertEqual(selection["actual_query"], expected)
        self.assertEqual(selection["selected_search_call_index"], 0)
        self.assertEqual(selection["comparison"]["query_match"], 1.0)
        self.assertEqual(len(selection["search_query_candidates"]), 2)

    def test_search_query_candidates_ignore_http_failed_search_results(self):
        calls = [
            {
                "tool": "api_request",
                "method": "POST",
                "path": "https://author.example.com/adobe/assets/search",
                "status": "passed",
                "input": {
                    "method": "POST",
                    "path": "https://author.example.com/adobe/assets/search",
                    "body": json.dumps({"query": [{"match": {"text": "dropped"}}], "limit": 20}),
                },
                "result": json.dumps({"status_code": 403, "error": "Access denied"}),
            },
            {
                "tool": "api_request",
                "method": "POST",
                "path": "https://author.example.com/adobe/assets/search",
                "status": "passed",
                "input": {
                    "method": "POST",
                    "path": "https://author.example.com/adobe/assets/search",
                    "body": json.dumps({"query": [{"match": {"text": "kept"}}], "limit": 20}),
                },
                "result": json.dumps({"status_code": 200, "error": None}),
            },
        ]

        candidates = self.eval_module.extract_search_query_candidates(calls)

        self.assertEqual(len(candidates), 1)
        self.assertEqual(candidates[0]["body"]["query"], [{"match": {"text": "kept"}}])
        self.assertEqual(candidates[0]["tool_call_index"], 1)

    def test_search_query_candidates_preserve_future_top_level_body_fields(self):
        calls = [
            {
                "tool": "api_request",
                "method": "POST",
                "path": "https://author.example.com/adobe/assets/search",
                "status": "passed",
                "input": {
                    "method": "POST",
                    "path": "https://author.example.com/adobe/assets/search",
                    "body": json.dumps(
                        {
                            "query": [{"match": {"text": "coffee"}}],
                            "limit": 20,
                            "rankingStrategy": "usageFrequency",
                        }
                    ),
                },
                "result": json.dumps({"status_code": 200, "error": None}),
            }
        ]

        candidates = self.eval_module.extract_search_query_candidates(calls)

        self.assertEqual(candidates[0]["body"]["rankingStrategy"], "usageFrequency")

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

    def test_extracts_facets_from_successful_search_post(self):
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
                                            "query": [
                                                {
                                                    "term": {
                                                        "assetMetadata.dam:status": [
                                                            "approved",
                                                        ]
                                                    }
                                                }
                                            ],
                                            "limit": 20,
                                            "facets": [
                                                {
                                                    "type": "CATEGORY",
                                                    "field": "assetMetadata.dam:status",
                                                    "id": "dam_status",
                                                    "size": 25,
                                                }
                                            ],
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
                "query": [{"term": {"assetMetadata.dam:status": ["approved"]}}],
                "limit": 20,
                "facets": [
                    {
                        "type": "CATEGORY",
                        "field": "assetMetadata.dam:status",
                        "id": "dam_status",
                        "size": 25,
                    }
                ],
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

    def test_compares_missing_match_mode_as_fulltext_default(self):
        expected = {
            "query": [
                {
                    "match": {
                        "text": "image/",
                        "mode": "FULLTEXT",
                        "fields": ["repositoryMetadata.dc:format"],
                        "operator": "startsWith",
                    }
                },
                {"match": {"text": "Houseblend", "fields": ["repositoryMetadata.repo:name"]}},
            ],
            "limit": 5,
        }
        actual = {
            "query": [
                {
                    "match": {
                        "text": "image/",
                        "fields": ["repositoryMetadata.dc:format"],
                        "operator": "startsWith",
                    }
                },
                {"match": {"text": "Houseblend", "mode": "FULLTEXT", "fields": ["repositoryMetadata.repo:name"]}},
            ],
            "limit": 5,
        }

        comparison = self.eval_module.compare_queries(expected, actual)

        self.assertTrue(comparison["overall_pass"])
        self.assertEqual(comparison["query_match"], 1.0)
        self.assertEqual(comparison["missing_clauses"], [])
        self.assertEqual(comparison["extra_clauses"], [])

    def test_extra_actual_clause_fails_strict_query_equality(self):
        expected = {
            "query": [
                {"term": {"repositoryMetadata.repo:ancestors": ["/content/dam/agent-test"]}},
            ],
            "limit": 5,
        }
        actual = {
            "query": [
                {"term": {"repositoryMetadata.repo:ancestors": ["/content/dam/agent-test"]}},
                {"term": {"assetMetadata.dam:status": ["approved"]}},
            ],
            "limit": 5,
        }

        comparison = self.eval_module.compare_queries(expected, actual)

        self.assertFalse(comparison["overall_pass"])
        self.assertFalse(comparison["query_exact"])
        self.assertEqual(comparison["missing_clauses"], [])
        self.assertEqual(len(comparison["extra_clauses"]), 1)

    def test_exact_query_match_sets_query_exact_true(self):
        expected = {
            "query": [
                {"term": {"repositoryMetadata.repo:ancestors": ["/content/dam/agent-test"]}},
                {"term": {"assetMetadata.dam:status": ["approved"]}},
            ],
            "limit": 5,
        }
        actual = {
            "query": [
                {"term": {"assetMetadata.dam:status": ["approved"]}},
                {"term": {"repositoryMetadata.repo:ancestors": ["/content/dam/agent-test"]}},
            ],
            "limit": 5,
        }

        comparison = self.eval_module.compare_queries(expected, actual)

        self.assertTrue(comparison["query_exact"])
        self.assertTrue(comparison["overall_pass"])

    def test_top_level_and_group_matches_equivalent_top_level_clauses(self):
        range_clause = {
            "range": {
                "assetMetadata.dam:scene7PublishTimeStamp": {
                    "gte": "2023-10-02T00:00:00.000Z",
                    "lt": "2023-10-05T00:00:00.000Z",
                }
            }
        }
        term_clause = {"term": {"assetMetadata.dam:scene7FileStatus": ["PublishComplete"]}}
        path_clause = {"term": {"repositoryMetadata.repo:ancestors": ["/content/dam/agent-test"]}}
        expected = {"query": [path_clause, {"and": [range_clause, term_clause]}], "limit": 20}
        actual = {"query": [path_clause, term_clause, range_clause], "limit": 20}

        comparison = self.eval_module.compare_queries(expected, actual)

        self.assertTrue(comparison["query_exact"])
        self.assertTrue(comparison["overall_pass"])
        self.assertEqual(comparison["missing_clauses"], [])
        self.assertEqual(comparison["extra_clauses"], [])

        # Same equivalence in the other direction: actual nests, expected is flat.
        reverse = self.eval_module.compare_queries(
            {"query": [path_clause, range_clause, term_clause], "limit": 20},
            {"query": [{"and": [path_clause, {"and": [range_clause, term_clause]}]}], "limit": 20},
        )
        self.assertTrue(reverse["query_exact"])
        self.assertTrue(reverse["overall_pass"])

    def test_upper_bound_lte_end_of_day_matches_lt_next_day(self):
        field = "repositoryMetadata.repo:createDate"
        expected = {
            "query": [{"range": {field: {"gte": "2023-04-01T00:00:00.000Z", "lt": "2023-07-01T00:00:00.000Z"}}}],
            "limit": 20,
        }
        actual = {
            "query": [{"range": {field: {"gte": "2023-04-01T00:00:00.000Z", "lte": "2023-06-30T23:59:59.999Z"}}}],
            "limit": 20,
        }

        comparison = self.eval_module.compare_queries(expected, actual)

        self.assertTrue(comparison["query_exact"])
        self.assertTrue(comparison["overall_pass"])
        self.assertEqual(comparison["missing_clauses"], [])
        self.assertEqual(comparison["extra_clauses"], [])

    def test_lower_bound_gt_prev_day_matches_gte_start_of_day(self):
        field = "repositoryMetadata.repo:createDate"
        expected = {
            "query": [{"range": {field: {"gte": "2023-04-01T00:00:00.000Z", "lt": "2023-07-01T00:00:00.000Z"}}}],
            "limit": 20,
        }
        actual = {
            "query": [{"range": {field: {"gt": "2023-03-31T23:59:59.999Z", "lt": "2023-07-01T00:00:00.000Z"}}}],
            "limit": 20,
        }

        comparison = self.eval_module.compare_queries(expected, actual)

        self.assertTrue(comparison["query_exact"])
        self.assertTrue(comparison["overall_pass"])

    def test_numeric_range_bounds_are_not_treated_as_interchangeable(self):
        # gt/gte equivalence depends on a known granularity (1ms for timestamps).
        # Numeric bounds have no such guarantee, so they must stay compared exactly.
        field = "assetMetadata.tiff:imageWidth"
        expected = {"query": [{"range": {field: {"gte": 100}}}], "limit": 20}
        actual = {"query": [{"range": {field: {"gt": 99}}}], "limit": 20}

        comparison = self.eval_module.compare_queries(expected, actual)

        self.assertFalse(comparison["overall_pass"])

    def test_single_child_boolean_groups_collapse_to_child(self):
        term_clause = {"term": {"assetMetadata.dam:status": ["approved"]}}
        expected = {"query": [term_clause], "limit": 20}
        actual = {"query": [{"or": [term_clause]}], "limit": 20}

        comparison = self.eval_module.compare_queries(expected, actual)

        self.assertTrue(comparison["query_exact"])
        self.assertTrue(comparison["overall_pass"])

    def test_zero_term_or_not_exists_folds_to_bare_zero_term(self):
        field = "assetMetadata.referenceCount"
        expected = {"query": [{"term": {field: [0]}}], "limit": 20}
        actual = {
            "query": [
                {
                    "or": [
                        {"term": {field: [0]}},
                        {"not": [{"exists": {"field": field}}]},
                    ]
                }
            ],
            "limit": 20,
        }

        comparison = self.eval_module.compare_queries(expected, actual)

        self.assertTrue(comparison["query_exact"])
        self.assertTrue(comparison["overall_pass"])

    def test_non_zero_term_or_not_exists_does_not_fold(self):
        field = "assetMetadata.dam:status"
        expected = {"query": [{"term": {field: ["approved"]}}], "limit": 20}
        actual = {
            "query": [
                {
                    "or": [
                        {"term": {field: ["approved"]}},
                        {"not": [{"exists": {"field": field}}]},
                    ]
                }
            ],
            "limit": 20,
        }

        comparison = self.eval_module.compare_queries(expected, actual)

        self.assertFalse(comparison["query_exact"])
        self.assertFalse(comparison["overall_pass"])

    def test_zero_term_or_not_exists_on_different_fields_does_not_fold(self):
        expected = {"query": [{"term": {"assetMetadata.referenceCount": [0]}}], "limit": 20}
        actual = {
            "query": [
                {
                    "or": [
                        {"term": {"assetMetadata.referenceCount": [0]}},
                        {"not": [{"exists": {"field": "assetMetadata.downloadCount"}}]},
                    ]
                }
            ],
            "limit": 20,
        }

        comparison = self.eval_module.compare_queries(expected, actual)

        self.assertFalse(comparison["query_exact"])
        self.assertFalse(comparison["overall_pass"])

    def test_or_group_is_not_flattened_into_top_level(self):
        clause_a = {"term": {"assetMetadata.dam:status": ["approved"]}}
        clause_b = {"term": {"assetMetadata.dam:status": ["rejected"]}}
        expected = {"query": [{"or": [clause_a, clause_b]}], "limit": 20}
        actual = {"query": [clause_a, clause_b], "limit": 20}

        comparison = self.eval_module.compare_queries(expected, actual)

        self.assertFalse(comparison["query_exact"])
        self.assertFalse(comparison["overall_pass"])

    def test_field_less_text_match_is_token_order_and_case_insensitive(self):
        expected = {"query": [{"match": {"text": "Hero Coffee Fall", "mode": "HYBRID"}}], "limit": 5}
        actual = {"query": [{"match": {"text": "fall coffee hero", "mode": "HYBRID"}}], "limit": 5}

        comparison = self.eval_module.compare_queries(expected, actual)

        self.assertTrue(comparison["overall_pass"])
        self.assertTrue(comparison["query_exact"])
        self.assertEqual(comparison["extra_clauses"], [])

    def test_field_less_text_match_is_count_sensitive_no_dedup(self):
        expected = {"query": [{"match": {"text": "coffee coffee", "mode": "HYBRID"}}], "limit": 5}
        actual = {"query": [{"match": {"text": "coffee", "mode": "HYBRID"}}], "limit": 5}

        comparison = self.eval_module.compare_queries(expected, actual)

        self.assertFalse(comparison["overall_pass"])

    def test_field_less_text_match_mode_must_match_exactly(self):
        expected = {"query": [{"match": {"text": "lifestyle", "mode": "HYBRID"}}], "limit": 5}
        actual = {"query": [{"match": {"text": "lifestyle", "mode": "FULLTEXT"}}], "limit": 5}

        comparison = self.eval_module.compare_queries(expected, actual)

        self.assertFalse(comparison["overall_pass"])

    def test_field_scoped_match_text_is_case_sensitive(self):
        expected = {
            "query": [{"match": {"text": "Houseblend", "fields": ["repositoryMetadata.repo:name"]}}],
            "limit": 5,
        }
        actual = {
            "query": [{"match": {"text": "houseblend", "fields": ["repositoryMetadata.repo:name"]}}],
            "limit": 5,
        }

        comparison = self.eval_module.compare_queries(expected, actual)

        self.assertFalse(comparison["overall_pass"])

    def test_term_value_is_case_sensitive(self):
        expected = {"query": [{"term": {"assetMetadata.dam:status": ["Approved"]}}], "limit": 5}
        actual = {"query": [{"term": {"assetMetadata.dam:status": ["approved"]}}], "limit": 5}

        comparison = self.eval_module.compare_queries(expected, actual)

        self.assertFalse(comparison["overall_pass"])

    def test_limit_mismatch_is_informational_and_does_not_gate_pass(self):
        expected = {
            "query": [{"term": {"repositoryMetadata.dc:format": ["image/svg+xml"]}}],
            "limit": 4,
        }
        actual = {
            "query": [{"term": {"repositoryMetadata.dc:format": ["image/svg+xml"]}}],
            "limit": 50,
        }

        comparison = self.eval_module.compare_queries(expected, actual)

        self.assertTrue(comparison["overall_pass"])
        self.assertFalse(comparison["limit_match"])
        self.assertEqual(comparison["wrong_fields"]["limit"], {"expected": 4, "actual": 50})

    def test_projected_field_mismatch_gates_pass(self):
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
        self.assertEqual(comparison["projected_fields_match"], 0.5)
        self.assertFalse(comparison["body_match"])
        self.assertIn("repositoryMetadata.dc:format", comparison["missing_clauses"][0])
        self.assertIn("match", comparison["extra_clauses"][0])
        self.assertEqual(
            comparison["wrong_fields"]["projectedFields"],
            {
                "missing_required": ["repositoryMetadata.repo:path"],
                "extra": ["assetMetadata.dc:title"],
            },
        )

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
        self.assertEqual(comparison["wrong_fields"]["sort"], {"expected": expected["sort"], "actual": actual["sort"]})

    def test_unexpected_sort_gates_pass_when_benchmark_has_no_sort_expectation(self):
        expected = {
            "query": [{"exists": {"assetMetadata.dc:title": True}}],
        }
        actual = {
            "query": [{"exists": {"assetMetadata.dc:title": True}}],
            "sort": [{"field": "repositoryMetadata.repo:createDate", "order": "DESC"}],
        }

        comparison = self.eval_module.compare_queries(expected, actual)

        self.assertFalse(comparison["sort_match"])
        self.assertFalse(comparison["body_match"])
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

    def test_every_request_body_field_except_limit_gates_pass(self):
        expected = {
            "query": [{"term": {"repositoryMetadata.dc:format": ["image/svg+xml"]}}],
            "limit": 4,
            "facets": [{"field": "repositoryMetadata.dc:format"}],
        }
        actual = {
            "query": [{"term": {"repositoryMetadata.dc:format": ["image/svg+xml"]}}],
            "limit": 50,
            "facets": [{"field": "assetMetadata.cq:tags"}],
        }

        comparison = self.eval_module.compare_queries(expected, actual)

        self.assertFalse(comparison["body_match"])
        self.assertFalse(comparison["overall_pass"])
        self.assertFalse(comparison["limit_match"])
        self.assertEqual(
            comparison["wrong_fields"]["facets"],
            {"expected": [{"field": "repositoryMetadata.dc:format"}], "actual": [{"field": "assetMetadata.cq:tags"}]},
        )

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

    def test_optional_projected_fields_do_not_gate_pass(self):
        expected = {
            "query": [],
            "limit": 20,
            "projectedFields": {
                "includes": ["assetMetadata.tiff:ImageWidth", "repositoryMetadata.repo:path"],
                "optionalIncludes": ["assetMetadata.tiff:ImageLength"],
            },
        }
        actual_with_optional = {
            "query": [],
            "limit": 20,
            "projectedFields": {
                "includes": [
                    "repositoryMetadata.repo:path",
                    "assetMetadata.tiff:ImageWidth",
                    "assetMetadata.tiff:ImageLength",
                ],
            },
        }
        actual_without_optional = {
            "query": [],
            "limit": 20,
            "projectedFields": {
                "includes": ["repositoryMetadata.repo:path", "assetMetadata.tiff:ImageWidth"],
            },
        }

        with_optional = self.eval_module.compare_queries(expected, actual_with_optional)
        without_optional = self.eval_module.compare_queries(expected, actual_without_optional)

        self.assertTrue(with_optional["overall_pass"])
        self.assertTrue(without_optional["overall_pass"])
        self.assertEqual(with_optional["projected_fields_match"], 1.0)
        self.assertEqual(without_optional["projected_fields_match"], 1.0)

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

    def test_format_case_run_started_returns_extractable_status_record(self):
        case = {"id": "COFFEE-EVAL-001", "description": "Find coffee assets"}

        record = self.eval_module.format_case_run_started(1, 2, case)

        self.assertEqual(
            record,
            {
                "index": 1,
                "total": 2,
                "id": "COFFEE-EVAL-001",
                "description": "Find coffee assets",
                "status": "running",
            },
        )

    def test_parse_args_keeps_eval_id_flag_support(self):
        args = self.eval_module.parse_args(["--eval-id", "COFFEE-EVAL-001"])

        self.assertEqual(self.eval_module.resolve_eval_id(args), "COFFEE-EVAL-001")

    def test_parse_args_defaults_to_ten_parallel_cases(self):
        args = self.eval_module.parse_args([])

        self.assertEqual(args.max_parallel, 10)

    def test_parse_ports_resolves_to_localhost_base_urls(self):
        args = self.eval_module.parse_args(["--ports", "8080,8088"])

        self.assertEqual(
            self.eval_module.resolve_base_urls(args),
            ["http://localhost:8080", "http://localhost:8088"],
        )

    def test_parse_ports_rejects_invalid_port_values(self):
        args = self.eval_module.parse_args(["--ports", "8080,not-a-port"])

        with self.assertRaisesRegex(RuntimeError, "Invalid port"):
            self.eval_module.resolve_base_urls(args)

    def test_case_backend_index_uses_numeric_suffix_modulo(self):
        self.assertEqual(self.eval_module.case_backend_index({"id": "FRS-001"}, 2), 0)
        self.assertEqual(self.eval_module.case_backend_index({"id": "FRS-002"}, 2), 1)
        self.assertEqual(self.eval_module.case_backend_index({"id": "FRS-003"}, 2), 0)
        self.assertEqual(self.eval_module.case_backend_index({"id": "ADV-J-036"}, 5), 0)

    def test_resolve_eval_id_rejects_conflicting_positional_and_flag_values(self):
        args = self.eval_module.parse_args(["ADV-A-001", "--eval-id", "COFFEE-EVAL-001"])

        with self.assertRaisesRegex(RuntimeError, "Conflicting eval ids"):
            self.eval_module.resolve_eval_id(args)

    def test_format_case_run_finished_returns_extractable_status_record(self):
        result = {
            "id": "COFFEE-EVAL-001",
            "description": "Find coffee assets",
            "user_prompt": "get me coffee assets",
            "passed": False,
            "duration_s": 1.2,
            "task_state": "failed",
            "error": None,
            "comparison": {
                "query_match": 0.0,
                "limit_match": False,
                "projected_fields_match": 0.5,
                "sort_match": True,
                "missing_clauses": [],
                "extra_clauses": [],
            },
            "reference_check": {"missing": []},
        }

        record = self.eval_module.format_case_run_finished(1, 2, result)

        self.assertEqual(record["index"], 1)
        self.assertEqual(record["total"], 2)
        self.assertEqual(record["id"], "COFFEE-EVAL-001")
        self.assertEqual(record["status"], "failed")
        self.assertFalse(record["passed"])
        self.assertEqual(record["duration_s"], 1.2)
        self.assertEqual(record["task_state"], "failed")
        self.assertEqual(record["comparison"]["query_match"], 0.0)
        self.assertNotIn("tool_calls", record)
        self.assertNotIn("trace_events", record)

    def test_print_case_finished_prints_status_only(self):
        result = {
            "id": "COFFEE-EVAL-001",
            "description": "Find coffee assets",
            "user_prompt": "get me coffee assets",
            "passed": True,
            "duration_s": 1.2,
            "task_state": "completed",
            "error": None,
            "comparison": {
                "query_match": 1.0,
                "limit_match": True,
                "projected_fields_match": 1.0,
                "sort_match": True,
                "missing_clauses": [],
                "extra_clauses": [],
            },
            "reference_check": {"missing": []},
        }
        output = io.StringIO()

        with redirect_stdout(output):
            self.eval_module.print_case_finished(1, 2, result)

        text = output.getvalue()
        self.assertEqual(text, "[1/2] COFFEE-EVAL-001 finished: PASS\n")
        self.assertNotIn("Tool calls:", text)
        self.assertNotIn("Stream events:", text)
        self.assertNotIn('"id": "COFFEE-EVAL-001"', text)
        self.assertNotIn('"user_prompt": "get me coffee assets"', text)
        self.assertNotIn('"comparison"', text)
        self.assertNotIn("duration_s", text)
        self.assertNotIn("task_state", text)
        self.assertNotIn("reference_check", text)
        self.assertNotIn("error", text)

    def test_main_writes_json_report_without_teeing_stdout(self):
        output = io.StringIO()

        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = Path(tmpdir) / "output.json"
            failed_output_path = Path(tmpdir) / "failed_tests.json"
            benchmark_path = Path(tmpdir) / "benchmark.json"
            benchmark_path.write_text(
                json.dumps(
                    [
                        {"id": "CASE-1", "description": "First case", "expected": {"query": [], "limit": 1}},
                        {"id": "CASE-2", "description": "Second case", "expected": {"query": [], "limit": 1}},
                    ]
                ),
                encoding="utf-8",
            )

            def fake_run_case(case, base_url, headers, timeout_s=300):
                tool_calls = [
                    {
                        "tool": "api_request",
                        "method": "POST",
                        "path": "/adobe/assets/search",
                        "status": "failed" if case["id"] == "CASE-2" else "passed",
                        "duration_s": 0.25,
                        "input": {"method": "POST", "body": {"query": [], "limit": 1}},
                        "result": {"status": 200 if case["id"] == "CASE-1" else 400},
                    }
                ]
                return {
                    "id": case["id"],
                    "description": case["description"],
                    "passed": case["id"] == "CASE-1",
                    "duration_s": 0.5,
                    "task_state": "completed",
                    "error": None if case["id"] == "CASE-1" else "query mismatch",
                    "expected_query": case["expected"],
                    "comparison": {
                        "query_match": 1.0 if case["id"] == "CASE-1" else 0.0,
                        "limit_match": case["id"] == "CASE-1",
                        "projected_fields_match": 1.0 if case["id"] == "CASE-1" else 0.5,
                        "sort_match": case["id"] == "CASE-1",
                        "missing_clauses": [] if case["id"] == "CASE-1" else ["term(repositoryMetadata.dc:format=[\"image/png\"])"],
                        "extra_clauses": [] if case["id"] == "CASE-1" else ["match(mode=\"HYBRID\", text=\"png\")"],
                    },
                    "reference_check": {
                        "passed": case["id"] == "CASE-1",
                        "missing": [] if case["id"] == "CASE-1" else ["references/api_specs/assets_search.yaml"],
                    },
                    "tool_calls": tool_calls,
                    "trace_events": [{"kind": "status-update"}],
                }

            self.eval_module.validate_credentials = lambda: {"Authorization": "Bearer token"}
            self.eval_module.check_health = lambda base_url: None
            self.eval_module.run_case = fake_run_case

            with redirect_stdout(output):
                exit_code = self.eval_module.main(
                    [
                        "--benchmark",
                        str(benchmark_path),
                        "--output",
                        str(output_path),
                        "--failed-output",
                        str(failed_output_path),
                    ]
                )

            stdout = output.getvalue()
            report_text = output_path.read_text(encoding="utf-8")
            report = json.loads(report_text)
            failed_report = json.loads(failed_output_path.read_text(encoding="utf-8"))

        self.assertEqual(exit_code, 1)
        self.assertIn("[1/2] CASE-1 running: First case", stdout)
        self.assertIn("[1/2] CASE-1 finished: PASS", stdout)
        self.assertIn("[2/2] CASE-2 running: Second case", stdout)
        self.assertIn("[2/2] CASE-2 finished: FAIL", stdout)
        self.assertIn("=== Summary ===", stdout)
        self.assertIn("Passed: 1/2 (50.0%)", stdout)
        self.assertIn("Failed: 1/2", stdout)
        self.assertIn("Failure ratio: 1/2 (50.0%)", stdout)
        self.assertIn(f"Wrote full report to {output_path.resolve()}", stdout)
        self.assertIn(f"Wrote 1 failed test(s) to {failed_output_path.resolve()}", stdout)
        self.assertNotIn('"id": "CASE-1"', stdout)
        self.assertNotIn('"id": "CASE-2"', stdout)
        self.assertNotIn('"user_prompt": null', stdout)
        self.assertNotIn('"comparison"', stdout)
        self.assertNotIn("query mismatch", stdout)
        self.assertNotIn("Missing reference read", stdout)
        self.assertNotIn('"tool": "api_request"', stdout)
        self.assertEqual(report["summary"]["total"], 2)
        self.assertEqual(report["summary"]["passed"], 1)
        self.assertNotIn("cases", report)
        self.assertNotIn("results", report)
        self.assertNotIn("base_url", report["tests"][0])
        self.assertNotIn("base_url", report["tests"][1])
        self.assertNotIn("base_url", report["events"][0])
        self.assertEqual(report["tests"][0]["status"], "passed")
        self.assertEqual(report["tests"][1]["status"], "failed")
        expected_tool_call = {
            "tool": "api_request",
            "method": "POST",
            "path": "/adobe/assets/search",
            "status": "passed",
            "duration_s": 0.25,
            "input": {"method": "POST", "body": {"query": [], "limit": 1}},
            "result": {"status": 200},
        }
        self.assertEqual(report["tests"][0]["tool_calls"], [expected_tool_call])
        self.assertNotIn("trace_events", report["tests"][0])
        self.assertNotIn("reference_check", report["tests"][0])
        tests_start = report_text.index('"tests"')
        second_test_start = report_text.index('"id": "CASE-2"', tests_start)
        first_test_text = report_text[tests_start:second_test_start]
        self.assertLess(first_test_text.index('"id": "CASE-1"'), first_test_text.index('"user_prompt"'))
        self.assertLess(first_test_text.index('"user_prompt"'), first_test_text.index('"comparison"'))
        self.assertLess(first_test_text.index('"comparison"'), first_test_text.index('"tool_calls"'))
        self.assertEqual(failed_report["summary"], {"total": 2, "failed": 1})
        failed_entry = failed_report["failed_tests"][0]
        self.assertEqual(failed_entry["id"], "CASE-2")
        self.assertNotIn("base_url", failed_entry)
        expected_failed_tool_call = {
            **expected_tool_call,
            "status": "failed",
            "result": {"status": 400},
        }
        self.assertEqual(failed_entry["tool_calls"], [expected_failed_tool_call])
        self.assertEqual(
            failed_entry["comparison"]["missing_clauses"],
            ['term(repositoryMetadata.dc:format=["image/png"])'],
        )
        self.assertEqual(failed_entry["expected_tool_calls"], {"query": [], "limit": 1})

    def test_main_health_checks_all_ports_and_reports_assigned_base_url(self):
        output = io.StringIO()
        checked_urls = []
        seen_run_urls = []

        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = Path(tmpdir) / "output.json"
            failed_output_path = Path(tmpdir) / "failed_tests.json"
            benchmark_path = Path(tmpdir) / "benchmark.json"
            benchmark_path.write_text(
                json.dumps(
                    [
                        {"id": "FRS-001", "description": "First case", "expected": {"query": [], "limit": 1}},
                        {"id": "FRS-002", "description": "Second case", "expected": {"query": [], "limit": 1}},
                    ]
                ),
                encoding="utf-8",
            )

            def fake_run_case(case, base_url, headers, timeout_s=300):
                seen_run_urls.append((case["id"], base_url))
                return {
                    "id": case["id"],
                    "description": case["description"],
                    "passed": True,
                    "duration_s": 0.01,
                    "task_state": "completed",
                    "error": None,
                    "comparison": {
                        "query_match": 1.0,
                        "limit_match": True,
                        "projected_fields_match": 1.0,
                        "sort_match": True,
                        "missing_clauses": [],
                        "extra_clauses": [],
                    },
                    "reference_check": {"passed": True, "missing": []},
                }

            self.eval_module.validate_credentials = lambda: {"Authorization": "Bearer token"}
            self.eval_module.check_health = lambda base_url: checked_urls.append(base_url)
            self.eval_module.run_case = fake_run_case

            with redirect_stdout(output):
                exit_code = self.eval_module.main(
                    [
                        "--benchmark",
                        str(benchmark_path),
                        "--output",
                        str(output_path),
                        "--failed-output",
                        str(failed_output_path),
                        "--ports",
                        "8080,8088",
                        "--max-parallel",
                        "2",
                    ]
                )

            report = json.loads(output_path.read_text(encoding="utf-8"))

        self.assertEqual(exit_code, 0)
        self.assertEqual(checked_urls, ["http://localhost:8080", "http://localhost:8088"])
        self.assertEqual(
            sorted(seen_run_urls),
            [("FRS-001", "http://localhost:8080"), ("FRS-002", "http://localhost:8088")],
        )
        self.assertEqual(
            [test["base_url"] for test in report["tests"]],
            ["http://localhost:8080", "http://localhost:8088"],
        )
        self.assertEqual(
            [event["base_url"] for event in report["events"] if event["status"] == "running"],
            ["http://localhost:8080", "http://localhost:8088"],
        )

    def test_main_runs_cases_with_bounded_parallelism_and_live_progress(self):
        output = io.StringIO()
        active_lock = threading.Lock()
        active_count = 0
        max_active_count = 0

        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = Path(tmpdir) / "output.json"
            benchmark_path = Path(tmpdir) / "benchmark.json"
            benchmark_cases = [
                {"id": f"CASE-{index}", "description": f"Case {index}", "expected": {"query": [], "limit": 1}}
                for index in range(1, 11)
            ]
            benchmark_path.write_text(json.dumps(benchmark_cases), encoding="utf-8")

            def fake_run_case(case, base_url, headers, timeout_s=300):
                nonlocal active_count, max_active_count
                with active_lock:
                    active_count += 1
                    max_active_count = max(max_active_count, active_count)
                time.sleep(0.02)
                with active_lock:
                    active_count -= 1
                return {
                    "id": case["id"],
                    "description": case["description"],
                    "passed": True,
                    "duration_s": 0.02,
                    "task_state": "completed",
                    "error": None,
                    "comparison": {
                        "query_match": 1.0,
                        "limit_match": True,
                        "projected_fields_match": 1.0,
                        "sort_match": True,
                        "missing_clauses": [],
                        "extra_clauses": [],
                    },
                    "reference_check": {"passed": True, "missing": []},
                }

            self.eval_module.validate_credentials = lambda: {"Authorization": "Bearer token"}
            self.eval_module.check_health = lambda base_url: None
            self.eval_module.run_case = fake_run_case
            self.eval_module.reap_stale_sandboxes = lambda stale_sandbox_age_s: None

            with redirect_stdout(output):
                exit_code = self.eval_module.main(
                    [
                        "--benchmark",
                        str(benchmark_path),
                        "--output",
                        str(output_path),
                        "--failed-output",
                        str(Path(tmpdir) / "failed_tests.json"),
                        "--max-parallel",
                        "5",
                    ]
                )

            stdout = output.getvalue()
            report = json.loads(output_path.read_text(encoding="utf-8"))

        self.assertEqual(exit_code, 0)
        self.assertGreater(max_active_count, 1)
        self.assertLessEqual(max_active_count, 5)
        self.assertIn("[1/10] CASE-1 running: Case 1", stdout)
        self.assertIn("[5/10] CASE-5 running: Case 5", stdout)
        self.assertIn("[10/10] CASE-10 finished: PASS", stdout)
        self.assertNotIn('"id": "CASE-1"', stdout)
        self.assertNotIn('"id": "CASE-10"', stdout)
        self.assertIn("=== Summary ===", stdout)
        self.assertIn("Passed: 10/10 (100.0%)", stdout)
        self.assertIn("Failed: 0/10", stdout)
        self.assertEqual(report["summary"]["total"], 10)
        self.assertEqual(report["summary"]["passed"], 10)
        self.assertEqual([case["id"] for case in report["tests"]], [case["id"] for case in benchmark_cases])
        self.assertEqual(len(report["events"]), 20)

    def test_run_cases_refills_from_same_backend_queue_only(self):
        start_order = []
        start_lock = threading.Lock()
        base_urls = ["http://localhost:8080", "http://localhost:8088"]
        cases = [
            {"id": f"FRS-{index:03d}", "description": f"Case {index}", "expected": {"query": [], "limit": 1}}
            for index in range(1, 7)
        ]

        def fake_run_case(case, base_url, headers, timeout_s=300):
            with start_lock:
                start_order.append((case["id"], base_url))
            time.sleep(0.08 if case["id"] == "FRS-002" else 0.01)
            return {
                "id": case["id"],
                "description": case["description"],
                "passed": True,
                "duration_s": 0.01,
                "task_state": "completed",
                "error": None,
                "comparison": None,
                "reference_check": {"passed": True, "missing": []},
            }

        self.eval_module.run_case = fake_run_case

        results, progress_events, _ = self.eval_module.run_cases(
            cases,
            base_url=base_urls,
            headers={"Authorization": "Bearer token"},
            timeout_s=300,
            max_parallel=2,
        )

        started_ids = [case_id for case_id, _ in start_order]
        self.assertLess(started_ids.index("FRS-003"), started_ids.index("FRS-004"))
        self.assertEqual(
            [base_url for case_id, base_url in start_order if int(case_id[-3:]) % 2 == 1],
            ["http://localhost:8080", "http://localhost:8080", "http://localhost:8080"],
        )
        self.assertEqual(
            [base_url for case_id, base_url in start_order if int(case_id[-3:]) % 2 == 0],
            ["http://localhost:8088", "http://localhost:8088", "http://localhost:8088"],
        )
        self.assertEqual([result["id"] for result in results], [case["id"] for case in cases])
        self.assertEqual(
            [event["base_url"] for event in progress_events if event["status"] == "running"],
            [base_url for _, base_url in start_order],
        )

    def test_run_cases_caps_parallelism_per_backend(self):
        active_lock = threading.Lock()
        active_by_url = {"http://localhost:8080": 0, "http://localhost:8088": 0}
        max_active_by_url = {"http://localhost:8080": 0, "http://localhost:8088": 0}
        cases = [
            {"id": f"FRS-{index:03d}", "description": f"Case {index}", "expected": {"query": [], "limit": 1}}
            for index in range(1, 21)
        ]

        def fake_run_case(case, base_url, headers, timeout_s=300):
            with active_lock:
                active_by_url[base_url] += 1
                max_active_by_url[base_url] = max(max_active_by_url[base_url], active_by_url[base_url])
            time.sleep(0.02)
            with active_lock:
                active_by_url[base_url] -= 1
            return {
                "id": case["id"],
                "description": case["description"],
                "passed": True,
                "duration_s": 0.02,
                "task_state": "completed",
                "error": None,
                "comparison": None,
                "reference_check": {"passed": True, "missing": []},
            }

        self.eval_module.run_case = fake_run_case

        results, _, _ = self.eval_module.run_cases(
            cases,
            base_url=["http://localhost:8080", "http://localhost:8088"],
            headers={"Authorization": "Bearer token"},
            timeout_s=300,
            max_parallel=10,
        )

        self.assertEqual(max_active_by_url, {"http://localhost:8080": 5, "http://localhost:8088": 5})
        self.assertEqual(
            [result["base_url"] for result in results].count("http://localhost:8080"),
            10,
        )
        self.assertEqual(
            [result["base_url"] for result in results].count("http://localhost:8088"),
            10,
        )

    def test_run_cases_rejects_max_parallel_below_backend_count(self):
        cases = [{"id": "FRS-001", "description": "Case 1", "expected": {"query": [], "limit": 1}}]

        with self.assertRaisesRegex(RuntimeError, "--max-parallel must be at least the number of AO backends"):
            self.eval_module.run_cases(
                cases,
                base_url=["http://localhost:8080", "http://localhost:8088"],
                headers={"Authorization": "Bearer token"},
                timeout_s=300,
                max_parallel=1,
            )

    def test_run_cases_does_not_reap_sandboxes_before_parallel_submission(self):
        cases = [
            {"id": f"CASE-{index}", "description": f"Case {index}", "expected": {"query": [], "limit": 1}}
            for index in range(1, 6)
        ]

        def fake_run_case(case, base_url, headers, timeout_s=300):
            time.sleep(0.01)
            return {
                "id": case["id"],
                "description": case["description"],
                "passed": True,
                "duration_s": 0.01,
                "task_state": "completed",
                "error": None,
                "comparison": None,
                "reference_check": {"passed": True, "missing": []},
            }

        self.eval_module.run_case = fake_run_case

        def fail_if_reaped(max_age_s):
            self.fail(f"run_cases should not reap stale sandboxes before submission: {max_age_s}")

        self.eval_module.reap_stale_sandboxes = fail_if_reaped

        results, _, _ = self.eval_module.run_cases(
            cases,
            base_url="http://localhost:8080",
            headers={"Authorization": "Bearer token"},
            timeout_s=300,
            max_parallel=3,
            stale_sandbox_age_s=900,
        )

        self.assertEqual(len(results), 5)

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

    def test_benchmark_keeps_agent_test_folder_expectations_at_named_folder(self):
        benchmark_path = EVAL_CASES_DIR / "benchmark.openapi_queries.v1.json"
        benchmark_cases = json.loads(benchmark_path.read_text(encoding="utf-8"))
        forbidden_paths = []
        for case in benchmark_cases:
            for clause in case.get("expected", {}).get("query", []):
                term = clause.get("term") if isinstance(clause, dict) else None
                if not isinstance(term, dict):
                    continue
                ancestors = term.get("repositoryMetadata.repo:ancestors") or []
                for ancestor in ancestors:
                    if isinstance(ancestor, str) and ancestor.startswith("/content/dam/agent-test/"):
                        forbidden_paths.append((case["id"], ancestor))

        self.assertEqual(forbidden_paths, [])

    def test_benchmark_uses_half_open_date_ranges(self):
        benchmark_path = EVAL_CASES_DIR / "benchmark.openapi_queries.v1.json"
        benchmark_cases = json.loads(benchmark_path.read_text(encoding="utf-8"))
        end_of_day_cases = [
            case["id"]
            for case in benchmark_cases
            if "T23:59:59.999Z" in json.dumps(case.get("expected", {}))
        ]

        self.assertEqual(end_of_day_cases, [])

    def test_published_benchmark_prompt_is_not_ambiguous(self):
        benchmark_path = EVAL_CASES_DIR / "benchmark.openapi_queries.v1.json"
        benchmark_cases = json.loads(benchmark_path.read_text(encoding="utf-8"))
        case = next(case for case in benchmark_cases if case["id"] == "ADV-G-019")

        self.assertIn("published to AEM", case["user_prompt"])

    def test_expired_assets_benchmark_prompt_anchors_reference_date(self):
        benchmark_path = EVAL_CASES_DIR / "benchmark.openapi_queries.v1.json"
        benchmark_cases = json.loads(benchmark_path.read_text(encoding="utf-8"))
        case = next(case for case in benchmark_cases if case["id"] == "ADV-J-036")
        expected = json.dumps(case["expected"])

        self.assertIn("Assume today is 2026-05-22", case["user_prompt"])
        self.assertIn("2026-05-23T00:00:00.000Z", expected)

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
        self.assertEqual(
            check["missing"],
            [
                "references/api_specs/assets_search.yaml",
                "scripts/metadata_resolver.py",
            ],
        )

    def test_reference_check_passes_when_assets_search_spec_and_resolver_run_first(self):
        tool_calls = [
            {
                "tool": "read",
                "status": "passed",
                "path": "/.ao/skills/discovery/references/api_specs/assets_search.yaml",
                "input": {"path": "/.ao/skills/discovery/references/api_specs/assets_search.yaml"},
            },
            {
                "tool": "bash",
                "status": "passed",
                "input": {
                    "command": "python3 /.ao/skills/discovery/scripts/metadata_resolver.py https://author.example.com --query 'approved assets'"
                },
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
        self.assertEqual(len(check["resolver_before_search"]), 1)

    def test_sse_parser_consumes_stream_to_eof_after_terminal_task_event(self):
        class FakeResponse:
            def __init__(self, lines):
                self.lines = list(lines)
                self.eof_read = False

            def readline(self):
                if not self.lines:
                    self.eof_read = True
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

        self.assertTrue(response.eof_read)
        self.assertEqual(len(frames), 2)
        self.assertEqual(frames[0]["result"]["status"]["state"], "completed")
        self.assertEqual(frames[1]["result"]["late"], True)

    def test_send_streaming_request_drains_stream_after_terminal_task_event(self):
        reads = []

        class FakeResponse:
            def __init__(self):
                self.lines = [
                    b'data: {"result":{"kind":"task","status":{"state":"completed"}}}\n',
                    b"\n",
                    b'data: {"result":{"kind":"task","status":{"state":"completed"},"metadata":{"episode_id":"episode-1"}}}\n',
                    b"\n",
                ]
                self.eof_read = False

            def __enter__(self):
                return self

            def __exit__(self, exc_type, exc, traceback):
                return False

            def readline(self):
                if not self.lines:
                    self.eof_read = True
                    return b""
                line = self.lines.pop(0)
                if b"episode-1" in line:
                    reads.append("trailing-task-read")
                return line

        response = FakeResponse()

        def fake_urlopen(request, timeout=None):
            return response

        original_urlopen = self.eval_module.urllib.request.urlopen
        self.eval_module.urllib.request.urlopen = fake_urlopen
        try:
            frames = self.eval_module.send_streaming_request(
                "http://localhost:8080",
                {"id": "CASE-1", "user_prompt": "find assets"},
                headers={"Authorization": "Bearer token"},
                timeout_s=300,
            )
        finally:
            self.eval_module.urllib.request.urlopen = original_urlopen

        self.assertTrue(response.eof_read)
        self.assertEqual(reads, ["trailing-task-read"])
        self.assertEqual(len(frames), 2)
        self.assertEqual(frames[0]["result"]["status"]["state"], "completed")
        self.assertEqual(frames[1]["result"]["metadata"]["episode_id"], "episode-1")

    def test_run_case_removes_sandbox_only_after_stream_eof(self):
        events = []

        class FakeResponse:
            def __init__(self):
                self.lines = [
                    b'data: {"result":{"kind":"task","metadata":{"episode_id":"episode-1"},"status":{"state":"completed"}}}\n',
                    b"\n",
                    b'data: {"result":{"late":true}}\n',
                    b"\n",
                ]

            def __enter__(self):
                return self

            def __exit__(self, exc_type, exc, traceback):
                return False

            def readline(self):
                if not self.lines:
                    events.append("eof")
                    return b""
                line = self.lines.pop(0)
                if b'"late":true' in line:
                    events.append("late-frame-read")
                return line

        def fake_urlopen(request, timeout=None):
            return FakeResponse()

        def fake_remove_sandbox_container(episode_id, case_id=""):
            events.append("cleanup")
            self.assertEqual(episode_id, "episode-1")
            self.assertEqual(case_id, "CASE-1")
            return True

        original_urlopen = self.eval_module.urllib.request.urlopen
        original_remove_sandbox_container = self.eval_module.remove_sandbox_container
        self.eval_module.urllib.request.urlopen = fake_urlopen
        self.eval_module.remove_sandbox_container = fake_remove_sandbox_container
        try:
            self.eval_module.run_case(
                {
                    "id": "CASE-1",
                    "description": "Case 1",
                    "user_prompt": "find assets",
                    "expected": {"query": [], "limit": 1},
                },
                base_url="http://localhost:8080",
                headers={"Authorization": "Bearer token"},
                timeout_s=300,
            )
        finally:
            self.eval_module.urllib.request.urlopen = original_urlopen
            self.eval_module.remove_sandbox_container = original_remove_sandbox_container

        self.assertEqual(events, ["late-frame-read", "eof", "cleanup"])

    def test_run_case_passes_matching_query_with_recorded_stream_timeout(self):
        body = {"query": [{"match": {"text": "coffee", "mode": "HYBRID"}}], "limit": 5}
        frames = [
            {
                "result": {
                    "artifact": {
                        "parts": [
                            {
                                "data": {
                                    "type": "tool-call",
                                    "toolCallId": "read-1",
                                    "toolName": "read",
                                    "status": "completed",
                                    "success": True,
                                    "arguments": {
                                        "path": "/.ao/skills/discovery/references/api_specs/assets_search.yaml"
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
                                    "toolCallId": "resolver-1",
                                    "toolName": "bash",
                                    "status": "completed",
                                    "success": True,
                                    "arguments": {
                                        "command": "python3 /.ao/skills/discovery/scripts/metadata_resolver.py https://author.example.com --query 'find assets'"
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
                                    "toolCallId": "search-1",
                                    "toolName": "api_request",
                                    "status": "completed",
                                    "success": True,
                                    "arguments": {
                                        "method": "POST",
                                        "path": "https://author.example.com/adobe/assets/search?allowUnsafeSearch=true",
                                        "body": body,
                                    },
                                }
                            }
                        ]
                    }
                }
            },
            {"type": "eval-timeout"},
        ]

        self.eval_module.send_streaming_request = lambda base_url, case, headers, timeout_s=300: frames

        output = io.StringIO()
        with redirect_stdout(output):
            result = self.eval_module.run_case(
                {
                    "id": "CASE-1",
                    "description": "Case 1",
                    "user_prompt": "find assets",
                    "expected": body,
                },
                base_url="http://localhost:8080",
                headers={"Authorization": "Bearer token"},
                timeout_s=300,
            )

        self.assertTrue(result["passed"])
        self.assertTrue(result["stream_timeout"])
        self.assertEqual(result["error"], "stream timed out after 300.0s")
        self.assertTrue(result["comparison"]["overall_pass"])
        self.assertTrue(result["reference_check"]["passed"])

    def test_non_timeout_error_detection_keeps_real_errors_failing(self):
        self.assertFalse(
            self.eval_module.has_non_timeout_error(
                "stream timed out after 300.0s",
                stream_timeout=True,
                timeout_s=300,
            )
        )
        self.assertTrue(
            self.eval_module.has_non_timeout_error(
                "connection reset",
                stream_timeout=True,
                timeout_s=300,
            )
        )

    def test_search_body_from_call_parses_stringified_body(self):
        call = {
            "tool": "api_request",
            "input": {
                "body": "{\"query\":[{\"match\":{\"text\":\"coffee\",\"mode\":\"HYBRID\"}}],\"limit\":5,\"facets\":[]}",
            },
        }

        body = self.eval_module.search_body_from_call(call)

        self.assertEqual(
            body,
            {"query": [{"match": {"text": "coffee", "mode": "HYBRID"}}], "limit": 5},
        )

    def test_search_body_from_call_preserves_facets(self):
        call = {
            "tool": "api_request",
            "input": {
                "body": json.dumps(
                    {
                        "query": [{"match": {"text": "coffee", "mode": "HYBRID"}}],
                        "limit": 5,
                        "facets": [
                            {
                                "type": "CATEGORY",
                                "field": "assetMetadata.dam:status",
                                "id": "dam_status",
                                "size": 25,
                            }
                        ],
                    }
                ),
            },
        }

        body = self.eval_module.search_body_from_call(call)

        self.assertEqual(
            body,
            {
                "query": [{"match": {"text": "coffee", "mode": "HYBRID"}}],
                "limit": 5,
                "facets": [
                    {
                        "type": "CATEGORY",
                        "field": "assetMetadata.dam:status",
                        "id": "dam_status",
                        "size": 25,
                    }
                ],
            },
        )

    def _search_call(self, text, *, status="passed", path="https://author.example.com/adobe/assets/search?allowUnsafeSearch=true"):
        return {
            "tool": "api_request",
            "method": "POST",
            "path": path,
            "status": status,
            "input": {
                "method": "POST",
                "path": path,
                "body": json.dumps({"query": [{"match": {"text": text, "mode": "HYBRID"}}], "limit": 5}),
            },
        }

    def _read_call(self, path):
        return {"tool": "read", "method": None, "path": path, "status": "passed", "input": {"path": path}}

    def test_match_expected_tool_calls_passes_when_present_in_order_with_gaps(self):
        actual = [
            self._read_call("references/api_specs/assets_search.yaml"),
            {"tool": "glob", "method": None, "path": "/.ao/", "status": "passed", "input": {}},
            self._search_call("coffee"),
        ]
        expected = [
            {"tool": "read", "path": "references/api_specs/assets_search.yaml"},
            {
                "tool": "api_request",
                "method": "POST",
                "path": "/adobe/assets/search",
                "expected": {"query": [{"match": {"text": "coffee", "mode": "HYBRID"}}], "limit": 5},
            },
        ]

        result = self.eval_module.match_expected_tool_calls(expected, actual)

        self.assertTrue(result["passed"])
        self.assertEqual(result["matched_count"], 2)
        self.assertEqual(result["total"], 2)
        self.assertEqual([match["actual_index"] for match in result["matches"]], [0, 2])

    def test_match_expected_tool_calls_fails_when_out_of_order(self):
        actual = [
            self._read_call("references/api_specs/assets_search.yaml"),
            self._search_call("coffee"),
        ]
        expected = [
            {
                "tool": "api_request",
                "method": "POST",
                "path": "/adobe/assets/search",
                "expected": {"query": [{"match": {"text": "coffee", "mode": "HYBRID"}}], "limit": 5},
            },
            {"tool": "read", "path": "references/api_specs/assets_search.yaml"},
        ]

        result = self.eval_module.match_expected_tool_calls(expected, actual)

        self.assertFalse(result["passed"])
        self.assertTrue(result["matches"][0]["matched"])
        self.assertFalse(result["matches"][1]["matched"])
        self.assertEqual(result["matches"][1]["actual_index"], None)

    def test_match_expected_tool_calls_reports_clause_diagnostics_on_body_mismatch(self):
        actual = [self._search_call("tea")]
        expected = [
            {
                "tool": "api_request",
                "method": "POST",
                "path": "/adobe/assets/search",
                "expected": {"query": [{"match": {"text": "coffee", "mode": "HYBRID"}}], "limit": 5},
            }
        ]

        result = self.eval_module.match_expected_tool_calls(expected, actual)

        self.assertFalse(result["passed"])
        self.assertFalse(result["matches"][0]["matched"])
        comparison = result["matches"][0]["comparison"]
        self.assertIsNotNone(comparison)
        self.assertEqual(comparison["query_match"], 0.0)
        self.assertTrue(comparison["missing_clauses"])

    def test_match_expected_tool_calls_maps_repeated_searches_to_distinct_indexes(self):
        actual = [self._search_call("coffee"), self._search_call("espresso")]
        expected = [
            {
                "tool": "api_request",
                "method": "POST",
                "path": "/adobe/assets/search",
                "expected": {"query": [{"match": {"text": "coffee", "mode": "HYBRID"}}], "limit": 5},
            },
            {
                "tool": "api_request",
                "method": "POST",
                "path": "/adobe/assets/search",
                "expected": {"query": [{"match": {"text": "espresso", "mode": "HYBRID"}}], "limit": 5},
            },
        ]

        result = self.eval_module.match_expected_tool_calls(expected, actual)

        self.assertTrue(result["passed"])
        self.assertEqual([match["actual_index"] for match in result["matches"]], [0, 1])

    def test_match_expected_tool_calls_requires_passed_status_for_body_entries(self):
        actual = [self._search_call("coffee", status="failed")]
        expected = [
            {
                "tool": "api_request",
                "method": "POST",
                "path": "/adobe/assets/search",
                "expected": {"query": [{"match": {"text": "coffee", "mode": "HYBRID"}}], "limit": 5},
            }
        ]

        result = self.eval_module.match_expected_tool_calls(expected, actual)

        self.assertFalse(result["passed"])
        self.assertFalse(result["matches"][0]["matched"])

    def test_main_writes_report_for_list_format_benchmark(self):
        output = io.StringIO()

        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = Path(tmpdir) / "output.json"
            benchmark_path = Path(tmpdir) / "benchmark.json"
            benchmark_path.write_text(
                json.dumps(
                    [
                        {
                            "id": "LIST-1",
                            "description": "ordered case",
                            "expected": [
                                {"tool": "read", "path": "references/api_specs/assets_search.yaml"},
                                {"tool": "api_request", "method": "POST", "path": "/adobe/assets/search"},
                            ],
                        }
                    ]
                ),
                encoding="utf-8",
            )

            def fake_run_case(case, base_url, headers, timeout_s=300):
                tool_calls = [
                    {"tool": "read", "method": None, "path": "references/api_specs/assets_search.yaml", "status": "passed", "input": {}},
                    {"tool": "api_request", "method": "POST", "path": "https://author.example.com/adobe/assets/search", "status": "passed", "input": {"method": "POST", "body": "{}"}},
                ]
                match = self.eval_module.match_expected_tool_calls(case["expected"], tool_calls)
                return {
                    "id": case["id"],
                    "description": case["description"],
                    "user_prompt": case.get("user_prompt"),
                    "passed": match["passed"],
                    "duration_s": 0.5,
                    "task_state": "completed",
                    "error": None,
                    "stream_timeout": False,
                    "expected_query": case["expected"],
                    "actual_query": None,
                    "comparison": None,
                    "tool_call_match": match,
                    "reference_check": {"passed": True, "missing": []},
                    "tool_calls": tool_calls,
                    "trace_events": [],
                }

            self.eval_module.validate_credentials = lambda: {"Authorization": "Bearer token"}
            self.eval_module.check_health = lambda base_url: None
            self.eval_module.run_case = fake_run_case

            with redirect_stdout(output):
                exit_code = self.eval_module.main(
                    [
                        "--benchmark",
                        str(benchmark_path),
                        "--output",
                        str(output_path),
                        "--failed-output",
                        str(Path(tmpdir) / "failed_tests.json"),
                    ]
                )

            stdout = output.getvalue()
            report = json.loads(output_path.read_text(encoding="utf-8"))

        self.assertEqual(exit_code, 0)
        self.assertIn("[1/1] LIST-1 finished: PASS", stdout)
        self.assertIn("Passed: 1/1 (100.0%)", stdout)
        self.assertEqual(report["summary"]["passed"], 1)
        test_entry = report["tests"][0]
        self.assertEqual(test_entry["tool_call_match"]["passed"], True)
        self.assertEqual(test_entry["tool_call_match"]["matched_count"], 2)
        self.assertEqual(report["events"][1]["tool_call_match"]["matched_count"], 2)


if __name__ == "__main__":
    unittest.main()
