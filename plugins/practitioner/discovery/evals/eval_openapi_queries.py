#!/usr/bin/env python3
"""Run OpenAPI query benchmarks through AO and compare traced search requests."""

from __future__ import annotations

import argparse
from collections import deque
from concurrent.futures import FIRST_COMPLETED, Future, ThreadPoolExecutor, wait
import hashlib
import json
import os
import re
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

# Make the sibling IMS token-minting module importable whether this file is run as a
# script or loaded via importlib (the test suite uses spec_from_file_location).
sys.path.insert(0, str(Path(__file__).resolve().parent))
import refresh_ims_token  # noqa: E402


EVAL_CASES_DIR = Path(__file__).resolve().parent / "cases"
DEFAULT_BENCHMARK = EVAL_CASES_DIR / "benchmark.openapi_queries.v1.json"
DEFAULT_OUTPUT = Path(__file__).with_name("output.json")
DEFAULT_FAILED_OUTPUT = Path(__file__).with_name("failed_tests.json")
DEFAULT_MAX_PARALLEL = 10
DEFAULT_STALE_SANDBOX_AGE_S = 300
SANDBOX_LABEL = "agent-platform.component=sandbox"
SEARCH_PATH = "/adobe/assets/search"
ASSETS_SEARCH_SPEC_PATH = "references/api_specs/assets_search.yaml"
METADATA_RESOLVER_SCRIPT_PATH = "scripts/metadata_resolver.py"
TERMINAL_TASK_STATES = {"completed", "failed", "canceled", "cancelled", "rejected", "input-required", "auth-required"}


def validate_credentials() -> dict[str, str]:
    org = os.environ.get("IMS_ORG", "")
    user = os.environ.get("IMS_USER", "")

    missing = [name for name, value in (("IMS_ORG", org), ("IMS_USER", user)) if not value]
    if missing:
        raise RuntimeError(f"Missing required environment variable(s): {', '.join(missing)}")

    # Mint a fresh token at startup (raises if IMS_CLIENT_ID/IMS_CLIENT_SECRET are missing).
    # S2S client_credentials tokens have a ~24h TTL, so a per-run mint covers the whole run.
    record = refresh_ims_token.mint_token()
    token = record["access_token"]
    ttl_hours = record["expires_in"] / 3600 if record["expires_in"] else 0
    print(
        f"[ims-token] minted fresh IMS token at {datetime.now(timezone.utc).isoformat()} "
        f"(expires_in={record['expires_in']}s, ttl≈{ttl_hours:.1f}h)",
        flush=True,
    )

    return {
        "Authorization": f"Bearer {token}",
        "x-user-id": user,
        "x-ims-user-id": user,
        "x-tenant-id": org,
        "x-gw-ims-org-id": org,
        "Content-Type": "application/json",
        "Accept": "text/event-stream",
    }


def check_health(base_url: str) -> None:
    url = f"{base_url.rstrip('/')}/health"
    request = urllib.request.Request(url, method="GET")
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            if response.status != 200:
                raise RuntimeError(f"AO health check failed: GET {url} returned {response.status}")
    except urllib.error.URLError as error:
        raise RuntimeError(f"AO health check failed: GET {url} did not return 200 ({error})") from error


def send_streaming_request(
    base_url: str,
    case: dict[str, Any],
    headers: dict[str, str],
    timeout_s: float = 300,
) -> list[dict[str, Any]]:
    case_id = case["id"]
    now = int(time.time())
    request_id = f"eval-{case_id}"
    context_id = f"eval-{case_id}-{now}-{uuid.uuid4().hex[:8]}"
    payload = {
        "jsonrpc": "2.0",
        "method": "message/stream",
        "params": {
            "contextId": context_id,
            "message": {
                "messageId": f"msg-{case_id}-{uuid.uuid4().hex[:8]}",
                "role": "user",
                "parts": [{"type": "text", "text": case["user_prompt"]}],
            },
        },
        "id": request_id,
    }

    request = urllib.request.Request(
        f"{base_url.rstrip('/')}/a2a/rpc",
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    frames: list[dict[str, Any]] = []
    deadline = time.monotonic() + timeout_s
    try:
        with urllib.request.urlopen(request, timeout=timeout_s) as response:
            try:
                for frame in parse_sse_stream(response, deadline=deadline):
                    frames.append(frame)
            except (TimeoutError, socket.timeout, OSError) as error:
                frames.append({"type": "eval-timeout", "error": str(error), "timeout_s": timeout_s})
            return frames
    except urllib.error.HTTPError as error:
        body = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"AO request failed for {case_id}: HTTP {error.code} {body[:500]}") from error
    except (TimeoutError, socket.timeout):
        frames.append({"type": "eval-timeout", "timeout_s": timeout_s})
        return frames
    except urllib.error.URLError as error:
        raise RuntimeError(f"AO request failed for {case_id}: {error}") from error


def parse_sse_stream(response: Any, deadline: float | None = None):
    data_lines: list[str] = []

    def flush_event():
        if not data_lines:
            return None
        raw = "\n".join(data_lines).strip()
        data_lines.clear()
        if not raw or raw == "[DONE]":
            return None
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return {"parse_error": True, "raw": raw[:500]}

    while True:
        if deadline is not None and time.monotonic() >= deadline:
            event = flush_event()
            if event is not None:
                yield event
            yield {"type": "eval-timeout"}
            return

        try:
            raw_line = response.readline()
        except (TimeoutError, socket.timeout):
            if deadline is not None and time.monotonic() >= deadline:
                event = flush_event()
                if event is not None:
                    yield event
                yield {"type": "eval-timeout"}
                return
            continue

        if not raw_line:
            break

        line = raw_line.decode("utf-8", errors="replace").rstrip("\r\n")
        if not line:
            event = flush_event()
            if event is not None:
                yield event
            continue
        if line.startswith(":"):
            continue
        if line.startswith("data:"):
            data_lines.append(line[5:].strip())

    event = flush_event()
    if event is not None:
        yield event


def event_payloads(event: Any) -> list[Any]:
    if not isinstance(event, dict):
        return []

    payloads: list[Any] = []
    for payload in (event.get("result"), event.get("params"), event):
        if payload is not None:
            payloads.append(payload)

    index = 0
    while index < len(payloads):
        payload = payloads[index]
        index += 1
        if not isinstance(payload, dict):
            continue

        nested_result = payload.get("result")
        if isinstance(nested_result, dict):
            payloads.append(nested_result)

        artifact = payload.get("artifact")
        if isinstance(artifact, dict):
            for part in artifact.get("parts", []):
                if isinstance(part, dict) and part.get("data") is not None:
                    payloads.append(part["data"])

    return payloads


def task_state_from_payload(data: Any) -> str | None:
    if not isinstance(data, dict):
        return None

    task = None
    if data.get("kind") == "status-update":
        status = data.get("status")
        if isinstance(status, dict) and status.get("state"):
            return status["state"]
        return data.get("state")
    if data.get("kind") == "task":
        task = data
    elif isinstance(data.get("result"), dict) and data["result"].get("kind") == "task":
        task = data["result"]
    if not task:
        return None

    status = task.get("status")
    if isinstance(status, dict) and status.get("state"):
        return status["state"]
    return task.get("state")


def is_terminal_task_event(event: Any) -> bool:
    for data in event_payloads(event):
        state = task_state_from_payload(data)
        if state in TERMINAL_TASK_STATES:
            return True
    return False


def collect_tool_call_details(frames: list[dict[str, Any]]) -> list[dict[str, Any]]:
    calls: dict[str, dict[str, Any]] = {}

    for frame in frames:
        for data in event_payloads(frame):
            if not isinstance(data, dict) or data.get("type") != "tool-call":
                continue

            call_id = data.get("toolCallId") or data.get("tool_call_id") or data.get("id")
            if not call_id:
                call_id = f"anonymous-{len(calls) + 1}"
            call = calls.setdefault(
                call_id,
                {
                    "id": call_id,
                    "tool": data.get("toolName") or data.get("tool_name") or "tool",
                },
            )

            tool_name = data.get("toolName") or data.get("tool_name")
            if tool_name:
                call["tool"] = tool_name
            arguments = data.get("arguments") or data.get("args") or data.get("input")
            if arguments is not None:
                call["arguments"] = parse_json_if_string(arguments)
            if data.get("statusUpdate"):
                call["status_update"] = data["statusUpdate"]
            if data.get("status"):
                call["raw_status"] = data["status"]
            if data.get("durationS") is not None:
                call["duration_s"] = data["durationS"]
            if data.get("success") is not None:
                call["success"] = data["success"]
            if data.get("result") is not None:
                call["result"] = data["result"]
            if data.get("error") is not None:
                call["error"] = data["error"]

    return list(calls.values())


def extract_tool_calls(frames: list[dict[str, Any]]) -> list[dict[str, Any]]:
    calls = collect_tool_call_details(frames)
    report_calls = []
    for call in calls:
        arguments = call.get("arguments") if isinstance(call.get("arguments"), dict) else {}
        success = call.get("success")
        if success is True:
            status = "passed"
        elif success is False:
            status = "failed"
        else:
            status = call.get("raw_status", "unknown")
        entry: dict[str, Any] = {
            "tool": call.get("tool", "tool"),
            "method": arguments.get("method"),
            "path": arguments.get("path"),
            "status": status,
            "duration_s": call.get("duration_s"),
            "input": call.get("arguments"),
        }
        if call.get("result") is not None:
            entry["result"] = call["result"]
        if call.get("error") is not None:
            entry["error"] = call["error"]
        report_calls.append(entry)

    return report_calls


def tool_call_path(call: dict[str, Any]) -> str:
    path = call.get("path")
    if path:
        return str(path)
    arguments = call.get("input") if isinstance(call.get("input"), dict) else {}
    return str(arguments.get("path") or "")


def tool_call_text(call: dict[str, Any]) -> str:
    parts = [tool_call_path(call)]
    arguments = call.get("input") if isinstance(call.get("input"), dict) else {}
    for key in ("cmd", "command", "script", "path"):
        value = arguments.get(key)
        if value:
            parts.append(str(value))
    return " ".join(parts)


def tool_call_method(call: dict[str, Any]) -> str:
    method = call.get("method")
    if method:
        return str(method).upper()
    arguments = call.get("input") if isinstance(call.get("input"), dict) else {}
    return str(arguments.get("method") or "").upper()


def is_passed_tool_call(call: dict[str, Any]) -> bool:
    return call.get("status") == "passed"


def validate_required_reference_reads(tool_calls: list[dict[str, Any]]) -> dict[str, Any]:
    """Ensure OpenAPI searches are preceded by their required spec reads."""

    search_call_index = None
    for index, call in enumerate(tool_calls):
        if call.get("tool") != "api_request":
            continue
        if tool_call_method(call) != "POST":
            continue
        if SEARCH_PATH not in tool_call_path(call):
            continue
        if not is_passed_tool_call(call):
            continue
        search_call_index = index

    if search_call_index is None:
        return {
            "passed": True,
            "required": [],
            "missing": [],
            "read_before_search": [],
        }

    calls_before_search = tool_calls[:search_call_index]
    read_before_search = [
        tool_call_path(call)
        for call in calls_before_search
        if call.get("tool") == "read" and is_passed_tool_call(call)
    ]
    resolver_before_search = [
        tool_call_text(call)
        for call in calls_before_search
        if is_passed_tool_call(call)
        and METADATA_RESOLVER_SCRIPT_PATH in tool_call_text(call)
    ]
    required = [ASSETS_SEARCH_SPEC_PATH, METADATA_RESOLVER_SCRIPT_PATH]
    missing = [
        ASSETS_SEARCH_SPEC_PATH
        if not any(ASSETS_SEARCH_SPEC_PATH in read_path for read_path in read_before_search)
        else None,
        METADATA_RESOLVER_SCRIPT_PATH
        if not resolver_before_search
        else None,
    ]
    missing = [path for path in missing if path]
    return {
        "passed": not missing,
        "required": required,
        "missing": missing,
        "read_before_search": read_before_search,
        "resolver_before_search": resolver_before_search,
    }


def project_search_body(body: dict[str, Any]) -> dict[str, Any]:
    return {
        key: value
        for key, value in body.items()
        if not (key == "facets" and not value)
    }


def tool_call_http_status(call: dict[str, Any]) -> int | None:
    result = parse_json_if_string(call.get("result"))
    if not isinstance(result, dict):
        return None

    status = result.get("status_code")
    if isinstance(status, int):
        return status
    if isinstance(status, str) and status.isdigit():
        return int(status)
    return None


def tool_call_has_error_result(call: dict[str, Any]) -> bool:
    result = parse_json_if_string(call.get("result"))
    return isinstance(result, dict) and result.get("error") not in (None, "")


def is_successful_search_call(call: dict[str, Any]) -> bool:
    if call.get("tool") != "api_request":
        return False
    if tool_call_method(call) != "POST":
        return False
    if SEARCH_PATH not in tool_call_path(call):
        return False
    if not is_passed_tool_call(call):
        return False

    http_status = tool_call_http_status(call)
    if http_status is not None:
        return 200 <= http_status < 300
    return not tool_call_has_error_result(call)


def extract_search_query_candidates(tool_calls: list[dict[str, Any]]) -> list[dict[str, Any]]:
    candidates: list[dict[str, Any]] = []
    for index, call in enumerate(tool_calls):
        if not is_successful_search_call(call):
            continue

        body = search_body_from_call(call)
        if body is None:
            continue

        candidate: dict[str, Any] = {
            "candidate_index": len(candidates),
            "tool_call_index": index,
            "body": body,
        }
        http_status = tool_call_http_status(call)
        if http_status is not None:
            candidate["http_status"] = http_status
        candidates.append(candidate)

    return candidates


def extract_search_query(frames: list[dict[str, Any]]) -> dict[str, Any] | None:
    candidates = extract_search_query_candidates(extract_tool_calls(frames))
    if not candidates:
        return None
    return candidates[-1]["body"]


def extract_task_state(frames: list[dict[str, Any]]) -> str | None:
    state = None
    terminal_state = None
    for frame in frames:
        for data in event_payloads(frame):
            next_state = task_state_from_payload(data)
            if not next_state:
                continue
            state = next_state
            if next_state in TERMINAL_TASK_STATES:
                terminal_state = next_state
    return terminal_state or state


def collect_trace_events(frames: list[dict[str, Any]]) -> list[dict[str, Any]]:
    events = []
    for frame in frames:
        result = frame.get("result") if isinstance(frame, dict) else None
        if not isinstance(result, dict):
            continue
        kind = result.get("kind")
        if kind == "status-update":
            status = result.get("status") if isinstance(result.get("status"), dict) else {}
            event = {
                "kind": kind,
                "state": status.get("state") or result.get("state"),
                "final": result.get("final"),
                "task_id": result.get("taskId"),
            }
            if result.get("metadata") is not None:
                event["metadata"] = result["metadata"]
            events.append(event)
            continue
        if kind == "artifact-update":
            artifact = result.get("artifact") if isinstance(result.get("artifact"), dict) else {}
            data_parts = [
                part["data"]
                for part in artifact.get("parts", [])
                if isinstance(part, dict) and part.get("data") is not None
            ]
            events.append(
                {
                    "kind": kind,
                    "artifact_id": artifact.get("artifactId"),
                    "name": artifact.get("name"),
                    "task_id": result.get("taskId"),
                    "data": data_parts,
                }
            )
            continue
        if kind == "task":
            status = result.get("status") if isinstance(result.get("status"), dict) else {}
            events.append(
                {
                    "kind": kind,
                    "state": status.get("state") or result.get("state"),
                    "task_id": result.get("id") or result.get("taskId"),
                }
            )
    return events


def extract_stream_timeout(frames: list[dict[str, Any]]) -> bool:
    return any(isinstance(frame, dict) and frame.get("type") == "eval-timeout" for frame in frames)


def has_non_timeout_error(error: str | None, stream_timeout: bool, timeout_s: float) -> bool:
    timeout_error = f"stream timed out after {timeout_s:.1f}s"
    return error is not None and not (stream_timeout and error == timeout_error)


def parse_json_if_string(value: Any) -> Any:
    if isinstance(value, str):
        try:
            return json.loads(value)
        except json.JSONDecodeError:
            return value
    return value


def flatten_same_operator(clauses: list[Any], operator: str) -> list[Any]:
    """Splice nested same-operator groups into their parent boolean context.

    ``and``/``or`` are associative, so ``{"and": [A, {"and": [B, C]}]}`` is
    semantically identical to ``{"and": [A, B, C]}``. The top-level ``query`` list
    is AND-combined, so flattening it with ``operator="and"`` makes a nested
    ``and`` group compare equal to the same clauses emitted at the top level.
    """

    flattened: list[Any] = []
    for clause in clauses:
        if isinstance(clause, dict) and set(clause) == {operator} and isinstance(clause[operator], list):
            flattened.extend(flatten_same_operator(clause[operator], operator))
        else:
            flattened.append(clause)
    return flattened


def fold_absent_as_zero(children: list[Any]) -> Any | None:
    """Fold ``or(term(field=[0]), not(exists(field)))`` to the bare zero term.

    For count-like numeric fields, a value of 0 and an absent property both mean
    "zero occurrences" — the property is typically only written once the first
    occurrence is counted. An agent that ORs the zero term with a missing-field
    check on the same field expresses the same user intent as the bare zero term,
    so the two shapes are graded as equal. The fold applies only to value ``[0]``
    with both branches on the same field; any other value keeps its semantics.
    """

    if len(children) != 2:
        return None

    term_clause = None
    not_exists_field = None
    for child in children:
        if isinstance(child, dict) and set(child) == {"term"} and isinstance(child["term"], dict):
            payload = child["term"]
            if len(payload) == 1 and next(iter(payload.values())) == [0]:
                term_clause = child
        elif isinstance(child, dict) and set(child) == {"not"}:
            inner = child["not"]
            inner = inner[0] if isinstance(inner, list) and len(inner) == 1 else inner
            if isinstance(inner, dict) and set(inner) == {"exists"} and isinstance(inner["exists"], dict):
                not_exists_field = inner["exists"].get("field")

    if term_clause is None or not_exists_field is None:
        return None
    if next(iter(term_clause["term"])) != not_exists_field:
        return None
    return term_clause


def normalize_clause(clause: Any) -> Any:
    if isinstance(clause, dict):
        if set(clause) == {"match"} and isinstance(clause["match"], dict):
            return {"match": normalize_match_payload(clause["match"])}
        if set(clause) == {"range"} and isinstance(clause["range"], dict):
            return {"range": normalize_range_payload(clause["range"])}
        if set(clause) in ({"and"}, {"or"}) and isinstance(next(iter(clause.values())), list):
            operator = next(iter(clause))
            children = flatten_same_operator(clause[operator], operator)
            # A single-child boolean group is semantically the child itself.
            if len(children) == 1:
                return normalize_clause(children[0])
            if operator == "or":
                folded = fold_absent_as_zero(children)
                if folded is not None:
                    return normalize_clause(folded)
            return {operator: sorted((normalize_clause(item) for item in children), key=canonical_json)}
        return {key: normalize_clause(clause[key]) for key in sorted(clause)}
    if isinstance(clause, list):
        return sorted((normalize_clause(item) for item in clause), key=canonical_json)
    return clause


def normalize_match_payload(match: dict[str, Any]) -> dict[str, Any]:
    """Normalize a ``match`` clause payload for equality comparison.

    Field-less full-text matches (no ``fields`` key) are free-text searches over the
    asset's overall metadata: their ``text`` is compared as a sorted, lowercased token
    list — order-insensitive and case-insensitive, but count-sensitive (no dedup), so
    "coffee coffee" differs from "coffee". Field-scoped matches (with ``fields``) stay
    exact and case-sensitive. For both kinds, ``mode == "FULLTEXT"`` is dropped so it is
    treated as equivalent to an absent mode (the API default), while other modes (e.g.
    HYBRID) are compared exactly.
    """

    is_field_less = "fields" not in match
    normalized: dict[str, Any] = {}
    for key in sorted(match):
        value = match[key]
        if key == "mode" and value == "FULLTEXT":
            continue
        if key == "text" and is_field_less and isinstance(value, str):
            normalized["text"] = sorted(value.lower().split())
        else:
            normalized[key] = normalize_clause(value)
    return normalized


# AEM search timestamps are always UTC ("Z"); other offsets are not expected.
ISO_DATETIME_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?Z$")


def parse_iso_datetime(value: Any) -> datetime | None:
    if not isinstance(value, str) or not ISO_DATETIME_RE.match(value):
        return None
    try:
        return datetime.fromisoformat(value[:-1])
    except ValueError:
        return None


def format_iso_datetime(value: datetime) -> str:
    return f"{value.strftime('%Y-%m-%dT%H:%M:%S')}.{value.microsecond // 1000:03d}Z"


def normalize_range_payload(range_clause: dict[str, Any]) -> dict[str, Any]:
    return {field: normalize_range_bounds(range_clause[field]) for field in sorted(range_clause)}


def normalize_range_bounds(bounds: Any) -> Any:
    """Canonicalize a range field's bounds to a half-open ``[gte, lt)`` interval.

    Over millisecond-precision timestamps each edge has two equivalent spellings:
    an inclusive bound and an exclusive bound one millisecond away. ``lte ==
    2023-06-30T23:59:59.999Z`` selects the same assets as ``lt ==
    2023-07-01T00:00:00.000Z``, and ``gt == 2023-03-31T23:59:59.999Z`` the same as
    ``gte == 2023-04-01T00:00:00.000Z``. Both spellings are folded to the half-open
    form (lower bound as ``gte``, upper bound as ``lt``) so they compare equal.
    Non-datetime bounds (e.g. numeric sizes, where gt/gte are not interchangeable
    without a known granularity) are left as the caller wrote them.
    """

    if not isinstance(bounds, dict):
        return normalize_clause(bounds)

    normalized: dict[str, Any] = {}
    for key in sorted(bounds):
        canonical_key, canonical_value = canonical_range_bound(key, bounds[key])
        normalized[canonical_key] = canonical_value
    return normalized


def canonical_range_bound(key: str, value: Any) -> tuple[str, Any]:
    parsed = parse_iso_datetime(value) if key in {"gte", "gt", "lt", "lte"} else None
    if parsed is None:
        return key, normalize_clause(value)
    if key == "gt":
        return "gte", format_iso_datetime(parsed + timedelta(milliseconds=1))
    if key == "lte":
        return "lt", format_iso_datetime(parsed + timedelta(milliseconds=1))
    # gte / lt are already the canonical half-open spellings; reformat to UTC.
    return key, format_iso_datetime(parsed)


def normalize_ordered(value: Any) -> Any:
    if isinstance(value, dict):
        return {key: normalize_ordered(value[key]) for key in sorted(value)}
    if isinstance(value, list):
        return [normalize_ordered(item) for item in value]
    return value


def normalize_projected_fields(value: Any) -> Any:
    value = parse_json_if_string(value)
    if isinstance(value, list):
        return {"includes": sorted(field for field in value if isinstance(field, str))}
    if isinstance(value, dict):
        normalized = {key: normalize_ordered(value[key]) for key in sorted(value)}
        if isinstance(value.get("includes"), list):
            normalized["includes"] = sorted(field for field in value["includes"] if isinstance(field, str))
        if isinstance(value.get("optionalIncludes"), list):
            normalized["optionalIncludes"] = sorted(
                field for field in value["optionalIncludes"] if isinstance(field, str)
            )
        return normalized
    return normalize_ordered(value)


def normalize_request_body_for_match(value: Any) -> Any:
    value = parse_json_if_string(value)
    if not isinstance(value, dict):
        return normalize_ordered(value)

    normalized = {}
    for key in sorted(value):
        if key in {"limit", "query"}:
            continue
        if key == "projectedFields":
            normalized[key] = normalize_projected_fields(value[key])
        else:
            normalized[key] = normalize_ordered(value[key])
    return normalized


def canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def clause_key(clause: Any) -> str:
    return canonical_json(normalize_clause(clause))


def format_clause(clause: Any) -> str:
    if not isinstance(clause, dict) or len(clause) != 1:
        return canonical_json(normalize_clause(clause))

    operator, payload = next(iter(clause.items()))
    if isinstance(payload, dict):
        parts = []
        for key in sorted(payload):
            value = payload[key]
            rendered = json.dumps(value, sort_keys=True, ensure_ascii=True)
            parts.append(f"{key}={rendered}")
        return f"{operator}({', '.join(parts)})"
    return f"{operator}({json.dumps(payload, sort_keys=True, ensure_ascii=True)})"


def compare_queries(expected: dict[str, Any], actual: dict[str, Any] | None) -> dict[str, Any]:
    actual = actual or {}
    # The top-level query list is AND-combined, so an `and` group at the top level is
    # semantically identical to its children as separate top-level clauses. Flatten
    # both sides before matching so the two shapes score the same.
    expected_clauses = flatten_same_operator(expected.get("query") or [], "and")
    actual_clauses = flatten_same_operator(actual.get("query") or [], "and")

    matched_actual_indexes: set[int] = set()
    matched_clauses = []
    missing = []
    matched = 0

    actual_keys = [clause_key(clause) for clause in actual_clauses]
    for expected_clause in expected_clauses:
        expected_key = clause_key(expected_clause)
        match_index = None
        for index, actual_key in enumerate(actual_keys):
            if index in matched_actual_indexes:
                continue
            if actual_key == expected_key:
                match_index = index
                break
        if match_index is None:
            missing.append(format_clause(expected_clause))
        else:
            matched += 1
            matched_clauses.append(format_clause(expected_clause))
            matched_actual_indexes.add(match_index)

    extra = [
        format_clause(clause)
        for index, clause in enumerate(actual_clauses)
        if index not in matched_actual_indexes
    ]

    query_match = 1.0 if not expected_clauses else matched / len(expected_clauses)
    # Strict equality: the query passes only when expected and actual clause sets are
    # identical — every expected clause matched and no extra actual clauses. query_match
    # (the recall ratio) is retained for diagnostics and candidate ranking only.
    query_exact = not missing and not extra
    fields = compare_fields(expected, actual)
    comparison = {
        "query_match": query_match,
        "query_exact": query_exact,
        "limit_match": fields["limit_match"],
        "projected_fields_match": fields["projected_fields_match"],
        "sort_match": fields["sort_match"],
        "body_match": fields["body_match"],
        "overall_pass": query_exact and fields["body_match"],
        "matched_clauses": matched_clauses,
        "missing_clauses": missing,
        "extra_clauses": extra,
    }
    if fields["wrong_fields"]:
        comparison["wrong_fields"] = fields["wrong_fields"]
    return comparison


def search_query_comparison_score(comparison: dict[str, Any]) -> tuple[int, int, float, float, int, int, int, int]:
    missing_count = len(comparison.get("missing_clauses") or [])
    extra_count = len(comparison.get("extra_clauses") or [])
    return (
        int(bool(comparison.get("overall_pass"))),
        int(bool(comparison.get("body_match"))),
        float(comparison.get("query_match") or 0.0),
        float(comparison.get("projected_fields_match") or 0.0),
        -missing_count,
        -extra_count,
        int(bool(comparison.get("limit_match"))),
        int(bool(comparison.get("sort_match"))),
    )


def select_best_search_query(expected: dict[str, Any], tool_calls: list[dict[str, Any]]) -> dict[str, Any]:
    candidates = extract_search_query_candidates(tool_calls)
    compared_candidates = []

    for candidate in candidates:
        comparison = compare_queries(expected, candidate["body"])
        compared_candidates.append({**candidate, "comparison": comparison})

    if not compared_candidates:
        return {
            "actual_query": None,
            "comparison": compare_queries(expected, None),
            "search_query_candidates": [],
            "selected_search_candidate_index": None,
            "selected_search_call_index": None,
        }

    selected = max(
        compared_candidates,
        key=lambda candidate: (
            search_query_comparison_score(candidate["comparison"]),
            candidate["tool_call_index"],
        ),
    )

    return {
        "actual_query": selected["body"],
        "comparison": selected["comparison"],
        "search_query_candidates": compared_candidates,
        "selected_search_candidate_index": selected["candidate_index"],
        "selected_search_call_index": selected["tool_call_index"],
    }


def compare_fields(expected: dict[str, Any], actual: dict[str, Any]) -> dict[str, Any]:
    projected = compare_projected_fields(expected.get("projectedFields"), actual.get("projectedFields"))
    expected_body = normalize_request_body_for_match(expected)
    actual_body = normalize_request_body_for_match(actual)
    wrong_fields = compare_wrong_fields(expected, actual, expected_body, actual_body, projected)

    return {
        "limit_match": expected.get("limit") == actual.get("limit"),
        "projected_fields_match": projected["projected_fields_match"],
        "sort_match": normalize_ordered(expected.get("sort")) == normalize_ordered(actual.get("sort")),
        "body_match": request_body_match(expected, actual, expected_body, actual_body),
        "wrong_fields": wrong_fields,
    }


def compare_wrong_fields(
    expected: dict[str, Any],
    actual: dict[str, Any],
    expected_body: dict[str, Any],
    actual_body: dict[str, Any],
    projected: dict[str, Any],
) -> dict[str, Any]:
    wrong_fields: dict[str, Any] = {}

    if expected.get("limit") != actual.get("limit"):
        wrong_fields["limit"] = {"expected": expected.get("limit"), "actual": actual.get("limit")}

    if normalize_ordered(expected.get("sort")) != normalize_ordered(actual.get("sort")):
        wrong_fields["sort"] = {"expected": expected.get("sort"), "actual": actual.get("sort")}

    projected_details = {
        "missing_required": projected.get("missing_required_fields") or [],
        "extra": projected.get("extra_fields") or [],
    }
    if projected_details["missing_required"] or projected_details["extra"]:
        wrong_fields["projectedFields"] = projected_details

    for key in sorted(set(expected_body) | set(actual_body)):
        if key in {"projectedFields", "sort"}:
            continue
        if expected_body.get(key) != actual_body.get(key):
            wrong_fields[key] = {"expected": expected.get(key), "actual": actual.get(key)}

    return wrong_fields


def projected_field_spec(value: Any) -> tuple[set[str], set[str]]:
    value = parse_json_if_string(value)
    if isinstance(value, dict):
        required = {field for field in (value.get("includes") or []) if isinstance(field, str)}
        optional = {field for field in (value.get("optionalIncludes") or []) if isinstance(field, str)}
        return required, optional
    if isinstance(value, list):
        return {field for field in value if isinstance(field, str)}, set()
    return set(), set()


def compare_projected_fields(expected: Any, actual: Any) -> dict[str, Any]:
    if expected is None:
        return {"projected_fields_match": 1.0}

    required, optional = projected_field_spec(expected)
    actual_fields = projected_field_names(actual)
    allowed = required | optional
    missing_required = required - actual_fields
    extra_fields = actual_fields - allowed

    if not required:
        projected_match = 1.0
    else:
        projected_match = len(required & actual_fields) / len(required)

    return {
        "projected_fields_match": projected_match,
        "missing_required_fields": sorted(missing_required),
        "extra_fields": sorted(extra_fields),
    }


def request_body_match(
    expected: dict[str, Any],
    actual: dict[str, Any],
    expected_body: dict[str, Any],
    actual_body: dict[str, Any],
) -> bool:
    expected_keys = set(expected_body) | set(actual_body)
    for key in expected_keys:
        if key == "projectedFields":
            if not projected_fields_body_match(expected.get("projectedFields"), actual.get("projectedFields")):
                return False
            continue
        if expected_body.get(key) != actual_body.get(key):
            return False
    return True


def projected_fields_body_match(expected: Any, actual: Any) -> bool:
    if expected is None:
        return True

    required, optional = projected_field_spec(expected)
    actual_fields = projected_field_names(actual)
    allowed = required | optional
    return required <= actual_fields and not (actual_fields - allowed)


def projected_field_names(value: Any) -> set[str]:
    value = parse_json_if_string(value)
    if isinstance(value, dict):
        value = value.get("includes") or []
    if not isinstance(value, list):
        return set()
    return {field for field in value if isinstance(field, str)}


def search_body_from_call(call: dict[str, Any]) -> dict[str, Any] | None:
    """Parse a tool call's request body and project the search-relevant fields."""

    arguments = call.get("input") if isinstance(call.get("input"), dict) else {}
    body = parse_json_if_string(arguments.get("body"))
    if not isinstance(body, dict):
        return None
    return project_search_body(body)


def tool_call_matches_filters(entry: dict[str, Any], call: dict[str, Any]) -> bool:
    """Return True when a call matches the entry's tool/method/path/status filters."""

    expected_tool = entry.get("tool")
    if expected_tool and call.get("tool") != expected_tool:
        return False
    expected_method = entry.get("method")
    if expected_method and tool_call_method(call) != str(expected_method).upper():
        return False
    expected_path = entry.get("path")
    if expected_path and str(expected_path) not in tool_call_path(call):
        return False
    expected_status = entry.get("status")
    if expected_status and call.get("status") != expected_status:
        return False
    return True


def tool_call_satisfies(entry: dict[str, Any], call: dict[str, Any]) -> tuple[bool, dict[str, Any] | None]:
    """Check a single expected tool call against an actual call.

    Returns (satisfied, comparison). The comparison is populated only when the
    entry carries an ``expected`` search body, so callers can surface diagnostics.
    """

    if not tool_call_matches_filters(entry, call):
        return False, None

    body_spec = entry.get("expected")
    if body_spec is None:
        return True, None
    if not is_passed_tool_call(call):
        return False, None
    comparison = compare_queries(body_spec, search_body_from_call(call))
    return bool(comparison["overall_pass"]), comparison


def best_effort_comparison(
    entry: dict[str, Any], actual_calls: list[dict[str, Any]], start: int
) -> dict[str, Any] | None:
    """Comparison against the nearest filter-matching candidate, for failure diagnostics."""

    body_spec = entry.get("expected")
    if body_spec is None:
        return None
    for call in actual_calls[start:]:
        if tool_call_matches_filters(entry, call):
            return compare_queries(body_spec, search_body_from_call(call))
    return None


def match_expected_tool_calls(
    expected_calls: list[dict[str, Any]], actual_calls: list[dict[str, Any]]
) -> dict[str, Any]:
    """Match expected tool calls against actual calls as an ordered subsequence.

    Greedy, left-to-right: a cursor advances past each matched actual index so the
    expected calls must appear in order, though other calls may be interspersed and
    repeated calls map to distinct actual indexes.
    """

    matches: list[dict[str, Any]] = []
    cursor = 0
    passed = True

    for entry in expected_calls:
        found_index = None
        comparison = None
        for index in range(cursor, len(actual_calls)):
            satisfied, candidate_comparison = tool_call_satisfies(entry, actual_calls[index])
            if satisfied:
                found_index = index
                comparison = candidate_comparison
                break

        if found_index is None:
            passed = False
            matches.append(
                {
                    "expected": entry,
                    "matched": False,
                    "actual_index": None,
                    "comparison": best_effort_comparison(entry, actual_calls, cursor),
                }
            )
        else:
            matches.append(
                {
                    "expected": entry,
                    "matched": True,
                    "actual_index": found_index,
                    "comparison": comparison,
                }
            )
            cursor = found_index + 1

    return {
        "passed": passed,
        "matched_count": sum(1 for match in matches if match["matched"]),
        "total": len(expected_calls),
        "matches": matches,
    }


def describe_expected_call(entry: dict[str, Any]) -> str:
    parts = [str(entry.get("tool") or "tool")]
    if entry.get("method"):
        parts.append(str(entry["method"]).upper())
    if entry.get("path"):
        parts.append(str(entry["path"]))
    return " ".join(parts)


def summarize_tool_call_match(tool_call_match: dict[str, Any]) -> dict[str, Any]:
    return {
        "passed": tool_call_match.get("passed"),
        "matched_count": tool_call_match.get("matched_count"),
        "total": tool_call_match.get("total"),
        "missing": [
            describe_expected_call(match["expected"])
            for match in tool_call_match.get("matches", [])
            if not match.get("matched")
        ],
    }


def extract_episode_id(frames: list[dict[str, Any]]) -> str | None:
    for frame in frames:
        if not isinstance(frame, dict):
            continue
        result = frame.get("result")
        if not isinstance(result, dict):
            continue
        metadata = result.get("metadata")
        if isinstance(metadata, dict) and metadata.get("episode_id"):
            return str(metadata["episode_id"])
    return None


def remove_sandbox_container(episode_id: str, case_id: str = "") -> bool:
    label = f"{case_id} " if case_id else ""
    try:
        find_result = subprocess.run(
            [
                "docker", "ps", "-aq",
                "--filter", f"label=agent-platform.episode-id={episode_id}",
                "--filter", f"label={SANDBOX_LABEL}",
            ],
            capture_output=True, text=True, timeout=10,
        )
        container_ids = find_result.stdout.strip().splitlines()
        if not container_ids:
            print(f"{label}sandbox removal: no container found for episode {episode_id}", flush=True)
            return False

        names_result = subprocess.run(
            ["docker", "inspect", "--format", "{{.Name}}", *container_ids],
            capture_output=True, text=True, timeout=10,
        )
        container_names = [n.lstrip("/") for n in names_result.stdout.strip().splitlines()] if names_result.returncode == 0 else container_ids

        result = subprocess.run(
            ["docker", "rm", "-f", *container_ids],
            capture_output=True, text=True, timeout=15,
        )
        if result.returncode != 0:
            print(f"{label}sandbox removal failed for episode {episode_id}: {result.stderr.strip()}", flush=True)
            return False
        print(f"{label}removed sandbox {', '.join(container_names)} (episode={episode_id})", flush=True)
        return True
    except FileNotFoundError:
        print(f"{label}sandbox removal skipped: docker not found", flush=True)
        return False
    except subprocess.TimeoutExpired:
        print(f"{label}sandbox removal timed out for episode {episode_id}", flush=True)
        return False


def reap_stale_sandboxes(max_age_s: float = DEFAULT_STALE_SANDBOX_AGE_S) -> int:
    try:
        running_result = subprocess.run(
            [
                "docker", "ps",
                "--filter", f"label={SANDBOX_LABEL}",
                "--format", "{{.ID}}\t{{.RunningFor}}",
            ],
            capture_output=True, text=True, timeout=10,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return 0

    stale_ids: list[str] = []
    if running_result.returncode == 0 and running_result.stdout.strip():
        for line in running_result.stdout.strip().splitlines():
            parts = line.split("\t", 1)
            if len(parts) != 2:
                continue
            container_id, running_for = parts
            if _running_for_exceeds(running_for, max_age_s):
                stale_ids.append(container_id)

    for status in ("created", "exited", "dead"):
        try:
            result = subprocess.run(
                [
                    "docker", "ps", "-aq",
                    "--filter", f"label={SANDBOX_LABEL}",
                    "--filter", f"status={status}",
                ],
                capture_output=True, text=True, timeout=10,
            )
        except (FileNotFoundError, subprocess.TimeoutExpired):
            continue
        if result.returncode == 0 and result.stdout.strip():
            stale_ids.extend(result.stdout.strip().splitlines())

    stale_ids = list(dict.fromkeys(stale_ids))

    if not stale_ids:
        return 0

    try:
        subprocess.run(
            ["docker", "rm", "-f", *stale_ids],
            capture_output=True, timeout=30,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return 0

    print(f"Reaped {len(stale_ids)} stale sandbox container(s)", flush=True)
    return len(stale_ids)


def _running_for_exceeds(running_for: str, max_age_s: float) -> bool:
    text = running_for.lower().strip()
    if "hour" in text or "day" in text or "week" in text or "month" in text or "year" in text:
        return True
    if "minute" in text:
        try:
            minutes = int(text.split()[0])
            return minutes * 60 >= max_age_s
        except (ValueError, IndexError):
            return False
    if "second" in text:
        try:
            seconds = int(text.split()[0])
            return seconds >= max_age_s
        except (ValueError, IndexError):
            return False
    return False


def run_case(case: dict[str, Any], base_url: str, headers: dict[str, str], timeout_s: float = 300) -> dict[str, Any]:
    start = time.time()
    frames: list[dict[str, Any]] = []
    error = None

    try:
        frames = send_streaming_request(base_url, case, headers, timeout_s=timeout_s)
    except Exception as exc:  # noqa: BLE001 - include per-case failures in the report.
        error = str(exc)

    episode_id = extract_episode_id(frames) if frames else None
    if episode_id:
        remove_sandbox_container(episode_id, case_id=case["id"])
    else:
        print(f"{case['id']} sandbox removal skipped: no episode_id in stream", flush=True)

    duration = time.time() - start
    stream_timeout = extract_stream_timeout(frames) if frames else False
    if stream_timeout and error is None:
        error = f"stream timed out after {timeout_s:.1f}s"
    non_timeout_error = has_non_timeout_error(error, stream_timeout, timeout_s)
    task_state = extract_task_state(frames) if frames else None
    tool_calls = extract_tool_calls(frames) if frames else []
    trace_events = collect_trace_events(frames) if frames else []
    reference_check = validate_required_reference_reads(tool_calls)

    expected = case["expected"]
    if isinstance(expected, list):
        search_query_candidates = extract_search_query_candidates(tool_calls)
        actual_query = search_query_candidates[-1]["body"] if search_query_candidates else None
        selected_search_candidate_index = None
        selected_search_call_index = None
        tool_call_match = match_expected_tool_calls(expected, tool_calls)
        comparison = None
        passed = tool_call_match["passed"] and reference_check["passed"] and not non_timeout_error
    else:
        search_selection = select_best_search_query(expected, tool_calls)
        actual_query = search_selection["actual_query"]
        comparison = search_selection["comparison"]
        search_query_candidates = search_selection["search_query_candidates"]
        selected_search_candidate_index = search_selection["selected_search_candidate_index"]
        selected_search_call_index = search_selection["selected_search_call_index"]
        tool_call_match = None
        passed = comparison["overall_pass"] and reference_check["passed"] and not non_timeout_error

    return {
        "id": case["id"],
        "description": case.get("description"),
        "user_prompt": case.get("user_prompt"),
        "passed": passed,
        "duration_s": round(duration, 3),
        "task_state": task_state,
        "error": error,
        "stream_timeout": stream_timeout,
        "expected_query": expected,
        "actual_query": actual_query,
        "search_query_candidates": search_query_candidates,
        "selected_search_candidate_index": selected_search_candidate_index,
        "selected_search_call_index": selected_search_call_index,
        "comparison": comparison,
        "tool_call_match": tool_call_match,
        "reference_check": reference_check,
        "tool_calls": tool_calls,
        "trace_events": trace_events,
    }


def load_benchmark(path: Path) -> list[dict[str, Any]]:
    with path.open(encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, list):
        raise RuntimeError(f"Benchmark file must contain a JSON array: {path}")
    return data


def filter_benchmark_cases(cases: list[dict[str, Any]], eval_id: str | None) -> list[dict[str, Any]]:
    if not eval_id:
        return cases

    filtered = [case for case in cases if case.get("id") == eval_id]
    if not filtered:
        raise RuntimeError(f"No benchmark case found for eval id: {eval_id}")
    return filtered


def resolve_eval_id(args: argparse.Namespace) -> str | None:
    positional_eval_id = getattr(args, "eval_id", None)
    flag_eval_id = getattr(args, "eval_id_option", None)
    if positional_eval_id and flag_eval_id and positional_eval_id != flag_eval_id:
        raise RuntimeError(f"Conflicting eval ids: {positional_eval_id} and {flag_eval_id}")
    return flag_eval_id or positional_eval_id


def resolve_base_urls(args: argparse.Namespace) -> list[str]:
    ports = getattr(args, "ports", None)
    if not ports:
        return [args.base_url]

    parsed_ports = []
    seen_ports = set()
    for raw_port in ports.split(","):
        port = raw_port.strip()
        if not port:
            raise RuntimeError(f"Invalid port in --ports: {ports}")
        if not port.isdigit():
            raise RuntimeError(f"Invalid port in --ports: {port}")
        port_number = int(port)
        if port_number < 1 or port_number > 65535:
            raise RuntimeError(f"Invalid port in --ports: {port}")
        if port_number in seen_ports:
            raise RuntimeError(f"Duplicate port in --ports: {port}")
        seen_ports.add(port_number)
        parsed_ports.append(f"http://localhost:{port_number}")

    if not parsed_ports:
        raise RuntimeError("--ports must include at least one port")
    return parsed_ports


def normalize_base_urls(base_url: str | list[str]) -> list[str]:
    if isinstance(base_url, str):
        return [base_url]
    base_urls = list(base_url)
    if not base_urls:
        raise RuntimeError("At least one AO base URL is required")
    return base_urls


def case_backend_index(case: dict[str, Any], backend_count: int) -> int:
    if backend_count < 1:
        raise RuntimeError("At least one AO backend is required")

    case_id = str(case.get("id") or "")
    match = re.search(r"(\d+)$", case_id)
    if match:
        return (int(match.group(1)) - 1) % backend_count

    digest = hashlib.sha256(case_id.encode("utf-8")).digest()
    return int.from_bytes(digest[:8], "big") % backend_count


def per_backend_worker_limits(max_parallel: int, backend_count: int) -> list[int]:
    if max_parallel < 1:
        raise RuntimeError("--max-parallel must be at least 1")
    if backend_count < 1:
        raise RuntimeError("At least one AO backend is required")
    if max_parallel < backend_count:
        raise RuntimeError("--max-parallel must be at least the number of AO backends")

    base_limit, remainder = divmod(max_parallel, backend_count)
    return [base_limit + (1 if index < remainder else 0) for index in range(backend_count)]


def case_label(case: dict[str, Any], max_length: int = 80) -> str:
    label = str(case.get("description") or case.get("user_prompt") or "")
    if len(label) <= max_length:
        return label
    return f"{label[: max_length - 3]}..."


def format_case_run_started(index: int, total: int, case: dict[str, Any], base_url: str | None = None) -> dict[str, Any]:
    record = {
        "index": index,
        "total": total,
        "id": case["id"],
        "description": case.get("description"),
        "status": "running",
    }
    if base_url is not None:
        record["base_url"] = base_url
    return record


def format_case_run_finished(index: int, total: int, result: dict[str, Any]) -> dict[str, Any]:
    record: dict[str, Any] = {
        "index": index,
        "total": total,
        "id": result["id"],
        "description": result.get("description"),
        "status": "passed" if result.get("passed") else "failed",
        "passed": bool(result.get("passed")),
        "duration_s": result.get("duration_s"),
        "task_state": result.get("task_state"),
        "error": result.get("error"),
        "stream_timeout": result.get("stream_timeout", False),
    }
    if result.get("base_url") is not None:
        record["base_url"] = result["base_url"]
    tool_call_match = result.get("tool_call_match")
    if tool_call_match is not None:
        record["tool_call_match"] = summarize_tool_call_match(tool_call_match)
    else:
        comparison = result.get("comparison") or {}
        record["comparison"] = {
            "query_match": comparison.get("query_match"),
            "limit_match": comparison.get("limit_match"),
            "projected_fields_match": comparison.get("projected_fields_match"),
            "sort_match": comparison.get("sort_match"),
            "body_match": comparison.get("body_match"),
            "missing_clauses": comparison.get("missing_clauses") or [],
            "extra_clauses": comparison.get("extra_clauses") or [],
            "wrong_fields": comparison.get("wrong_fields") or {},
        }
    return record


def print_case_started(index: int, total: int, case: dict[str, Any]) -> None:
    print(f"[{index}/{total}] {case['id']} running: {case_label(case)}", flush=True)


def print_case_finished(index: int, total: int, result: dict[str, Any]) -> None:
    mark = "PASS" if result.get("passed") else "FAIL"
    print(f"[{index}/{total}] {result['id']} finished: {mark}", flush=True)


def format_match_score(value: Any) -> str:
    if isinstance(value, int | float):
        return f"{float(value):.2f}"
    return "n/a"


def format_match_bool(value: Any) -> str:
    if value is True:
        return "ok"
    if value is False:
        return "fail"
    return "n/a"


def print_failure_summary(results: list[dict[str, Any]]) -> None:
    failed_results = [result for result in results if not result.get("passed")]
    if not failed_results:
        return

    print("=== Failures ===", flush=True)
    for result in failed_results:
        reference_check = result.get("reference_check") or {}
        tool_call_match = result.get("tool_call_match")
        if tool_call_match is not None:
            summary = summarize_tool_call_match(tool_call_match)
            print(
                f"{result['id']}: tool_calls matched {summary['matched_count']}/{summary['total']}",
                flush=True,
            )
            if result.get("error"):
                print(f"  Error: {result['error']}", flush=True)
            if summary["missing"]:
                print(f"  Missing tool calls: {'; '.join(summary['missing'])}", flush=True)
            for match in tool_call_match.get("matches", []):
                if match.get("matched") or not match.get("comparison"):
                    continue
                comparison = match["comparison"]
                label = describe_expected_call(match["expected"])
                if comparison.get("missing_clauses"):
                    print(f"  {label} missing clauses: {'; '.join(comparison['missing_clauses'])}", flush=True)
                if comparison.get("extra_clauses"):
                    print(f"  {label} extra clauses: {'; '.join(comparison['extra_clauses'])}", flush=True)
            if reference_check.get("missing"):
                print(f"  Missing reference read: {', '.join(reference_check['missing'])}", flush=True)
            continue

        comparison = result.get("comparison") or {}
        print(
            f"{result['id']}: "
            f"query={format_match_score(comparison.get('query_match'))} "
            f"sort={format_match_bool(comparison.get('sort_match'))} "
            f"projected_fields={format_match_score(comparison.get('projected_fields_match'))} "
            f"body={format_match_bool(comparison.get('body_match'))}",
            flush=True,
        )
        if result.get("error"):
            print(f"  Error: {result['error']}", flush=True)
        if comparison.get("missing_clauses"):
            print(f"  Missing clauses: {'; '.join(comparison['missing_clauses'])}", flush=True)
        if comparison.get("extra_clauses"):
            print(f"  Extra clauses: {'; '.join(comparison['extra_clauses'])}", flush=True)
        if reference_check.get("missing"):
            print(f"  Missing reference read: {', '.join(reference_check['missing'])}", flush=True)


def summarize(results: list[dict[str, Any]]) -> dict[str, Any]:
    total = len(results)
    passed = sum(1 for result in results if result["passed"])
    failed = total - passed
    avg_duration = sum(result["duration_s"] for result in results) / total if total else 0.0
    return {
        "total": total,
        "passed": passed,
        "failed": failed,
        "pass_rate": passed / total if total else 0.0,
        "avg_duration_s": round(avg_duration, 3),
    }


def build_output_report(
    summary: dict[str, Any],
    events: list[dict[str, Any]],
    cases: list[dict[str, Any]],
    results: list[dict[str, Any]],
) -> dict[str, Any]:
    return {
        "summary": summary,
        "events": events,
        "tests": [format_test_report_entry(result) for result in results],
    }


def format_test_report_entry(result: dict[str, Any]) -> dict[str, Any]:
    entry: dict[str, Any] = {
        "id": result["id"],
        "user_prompt": result.get("user_prompt"),
        "comparison": result.get("comparison") or {},
        "description": result.get("description"),
        "status": "passed" if result.get("passed") else "failed",
        "passed": bool(result.get("passed")),
        "duration_s": result.get("duration_s"),
        "task_state": result.get("task_state"),
        "error": result.get("error"),
        "stream_timeout": result.get("stream_timeout", False),
        "expected_query": result.get("expected_query"),
        "actual_query": result.get("actual_query"),
        "search_query_candidates": result.get("search_query_candidates") or [],
        "selected_search_candidate_index": result.get("selected_search_candidate_index"),
        "selected_search_call_index": result.get("selected_search_call_index"),
        "tool_calls": result.get("tool_calls") or [],
    }
    if result.get("base_url") is not None:
        entry["base_url"] = result["base_url"]
    if result.get("tool_call_match") is not None:
        entry["tool_call_match"] = result["tool_call_match"]
    return entry


def build_failed_tests_report(results: list[dict[str, Any]]) -> dict[str, Any]:
    failed_results = [result for result in results if not result.get("passed")]
    return {
        "summary": {
            "total": len(results),
            "failed": len(failed_results),
        },
        "failed_tests": [format_failed_test_entry(result) for result in failed_results],
    }


def format_failed_test_entry(result: dict[str, Any]) -> dict[str, Any]:
    entry: dict[str, Any] = {
        "id": result["id"],
        "user_prompt": result.get("user_prompt"),
        "description": result.get("description"),
        "duration_s": result.get("duration_s"),
        "task_state": result.get("task_state"),
        "error": result.get("error"),
        "stream_timeout": result.get("stream_timeout", False),
        "tool_calls": result.get("tool_calls") or [],
        "comparison": result.get("comparison") or {},
        "expected_tool_calls": result.get("expected_query"),
        "actual_query": result.get("actual_query"),
        "search_query_candidates": result.get("search_query_candidates") or [],
        "selected_search_candidate_index": result.get("selected_search_candidate_index"),
        "selected_search_call_index": result.get("selected_search_call_index"),
        "reference_check": result.get("reference_check") or {},
    }
    if result.get("base_url") is not None:
        entry["base_url"] = result["base_url"]
    if result.get("tool_call_match") is not None:
        entry["tool_call_match"] = result["tool_call_match"]
    return entry


def build_case_error_result(case: dict[str, Any], error: Exception, duration_s: float) -> dict[str, Any]:
    expected = case.get("expected")
    is_tool_call_list = isinstance(expected, list)
    if is_tool_call_list:
        comparison = None
        tool_call_match = {
            "passed": False,
            "matched_count": 0,
            "total": len(expected),
            "matches": [
                {"expected": entry, "matched": False, "actual_index": None, "comparison": None}
                for entry in expected
            ],
        }
    else:
        comparison = {
            "query_match": 0.0,
            "query_exact": False,
            "limit_match": False,
            "projected_fields_match": 0.0,
            "sort_match": False,
            "body_match": False,
            "overall_pass": False,
            "matched_clauses": [],
            "missing_clauses": [],
            "extra_clauses": [],
        }
        tool_call_match = None

    return {
        "id": case["id"],
        "description": case.get("description"),
        "user_prompt": case.get("user_prompt"),
        "passed": False,
        "duration_s": round(duration_s, 3),
        "task_state": None,
        "error": str(error),
        "stream_timeout": False,
        "expected_query": expected,
        "actual_query": None,
        "search_query_candidates": [],
        "selected_search_candidate_index": None,
        "selected_search_call_index": None,
        "comparison": comparison,
        "tool_call_match": tool_call_match,
        "reference_check": {
            "passed": False,
            "required": [],
            "missing": [],
            "read_before_search": [],
        },
        "tool_calls": [],
        "trace_events": [],
    }


def run_cases(
    cases: list[dict[str, Any]],
    base_url: str | list[str],
    headers: dict[str, str],
    timeout_s: float,
    max_parallel: int = DEFAULT_MAX_PARALLEL,
    stale_sandbox_age_s: float = DEFAULT_STALE_SANDBOX_AGE_S,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    total = len(cases)
    if total == 0:
        return [], [], []

    base_urls = normalize_base_urls(base_url)
    include_base_url = len(base_urls) > 1
    backend_limits = per_backend_worker_limits(max_parallel, len(base_urls))
    max_workers = min(max_parallel, total)
    indexed_cases = list(enumerate(cases, 1))
    backend_queues = [deque() for _ in base_urls]
    for index, case in indexed_cases:
        backend_queues[case_backend_index(case, len(base_urls))].append((index, case))

    results_by_index: list[dict[str, Any] | None] = [None] * total
    case_records_by_index: list[dict[str, Any] | None] = [None] * total
    progress_events: list[dict[str, Any]] = []
    running: dict[Future[dict[str, Any]], tuple[int, dict[str, Any], float, int, str]] = {}
    active_by_backend = [0] * len(base_urls)

    def submit_next_for_backend(executor: ThreadPoolExecutor, backend_index: int) -> bool:
        if active_by_backend[backend_index] >= backend_limits[backend_index]:
            return False
        if not backend_queues[backend_index]:
            return False

        index, case = backend_queues[backend_index].popleft()
        selected_base_url = base_urls[backend_index]
        started_base_url = selected_base_url if include_base_url else None
        started = format_case_run_started(index, total, case, started_base_url)
        progress_events.append(started)
        print_case_started(index, total, case)
        future = executor.submit(run_case, case, selected_base_url, headers, timeout_s=timeout_s)
        running[future] = (index, case, time.time(), backend_index, selected_base_url)
        active_by_backend[backend_index] += 1
        return True

    def fill_backend(executor: ThreadPoolExecutor, backend_index: int) -> None:
        while submit_next_for_backend(executor, backend_index):
            pass

    # Periodic stale-sandbox cleanup is disabled for autoresearch runs.
    # Keep per-case cleanup in run_case after AO returns output with an episode_id.
    # reap_stale_sandboxes(stale_sandbox_age_s)

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        for backend_index in range(len(base_urls)):
            fill_backend(executor, backend_index)

        while running:
            done, _ = wait(running, return_when=FIRST_COMPLETED)
            for future in done:
                index, case, started_at, backend_index, selected_base_url = running.pop(future)
                active_by_backend[backend_index] -= 1
                try:
                    result = future.result()
                except Exception as exc:  # noqa: BLE001 - preserve per-case failure reports.
                    result = build_case_error_result(case, exc, time.time() - started_at)
                if include_base_url:
                    result["base_url"] = selected_base_url
                else:
                    result.pop("base_url", None)

                results_by_index[index - 1] = result
                finished = format_case_run_finished(index, total, result)
                progress_events.append(finished)
                case_records_by_index[index - 1] = finished
                print_case_finished(index, total, result)
                submit_next_for_backend(executor, backend_index)

    return (
        [result for result in results_by_index if result is not None],
        progress_events,
        [record for record in case_records_by_index if record is not None],
    )


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("eval_id", nargs="?", help="Run only the benchmark case with this id")
    parser.add_argument("--benchmark", type=Path, default=DEFAULT_BENCHMARK)
    parser.add_argument("--base-url", default="http://localhost:8080")
    parser.add_argument("--manifest", default="aem-aia")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--failed-output", type=Path, default=DEFAULT_FAILED_OUTPUT,
                        help="Write failed tests (with comparison info) to this file (default: failed_tests.json)")
    parser.add_argument("--case-timeout", type=float, default=300.0)
    parser.add_argument("--max-parallel", type=int, default=DEFAULT_MAX_PARALLEL)
    parser.add_argument("--stale-sandbox-age", type=float, default=DEFAULT_STALE_SANDBOX_AGE_S,
                        help="Kill sandbox containers older than this many seconds (default: 300)")
    parser.add_argument("--ports", help="Comma-separated localhost AO ports, for example: 8080,8088")
    parser.add_argument("--eval-id", dest="eval_id_option", help="Run only the benchmark case with this id")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv or sys.argv[1:])

    try:
        headers = validate_credentials()
        base_urls = resolve_base_urls(args)
        for base_url in base_urls:
            check_health(base_url)
        cases = load_benchmark(args.benchmark)
        cases = filter_benchmark_cases(cases, resolve_eval_id(args))
    except Exception as exc:  # noqa: BLE001 - CLI should print clear failures.
        print(f"error: {exc}", file=sys.stderr)
        return 2

    try:
        results, progress_events, case_records = run_cases(
            cases,
            base_urls,
            headers,
            timeout_s=args.case_timeout,
            max_parallel=args.max_parallel,
            stale_sandbox_age_s=args.stale_sandbox_age,
        )
        summary = summarize(results)
    except Exception as exc:  # noqa: BLE001 - CLI should print clear failures.
        print(f"error: {exc}", file=sys.stderr)
        return 2

    args.output.parent.mkdir(parents=True, exist_ok=True)
    report = build_output_report(summary, progress_events, case_records, results)
    with args.output.open("w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2)
        handle.write("\n")

    args.failed_output.parent.mkdir(parents=True, exist_ok=True)
    failed_report = build_failed_tests_report(results)
    with args.failed_output.open("w", encoding="utf-8") as handle:
        json.dump(failed_report, handle, indent=2)
        handle.write("\n")

    print("=== Summary ===", flush=True)
    print(f"Passed: {summary['passed']}/{summary['total']} ({summary['pass_rate'] * 100:.1f}%)", flush=True)
    print(f"Failed: {summary['failed']}/{summary['total']}", flush=True)
    failure_rate = summary["failed"] / summary["total"] if summary["total"] else 0.0
    print(f"Failure ratio: {summary['failed']}/{summary['total']} ({failure_rate * 100:.1f}%)", flush=True)
    print(f"Wrote full report to {args.output.resolve()}", flush=True)
    print(f"Wrote {len(failed_report['failed_tests'])} failed test(s) to {args.failed_output.resolve()}", flush=True)
    return 0 if summary["failed"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
