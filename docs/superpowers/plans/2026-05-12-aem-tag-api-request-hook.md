# AEM Tag API Request Hook Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the dedicated `fetch_and_match_tags` tool in the discovery plugin with an `api_request` PostToolUse hook that transforms AEM QueryBuilder tag responses into the same JSON array string returned by the old tool.

**Architecture:** The discovery skill will call `api_request(service="aem", method="GET")` against `/bin/querybuilder.json` for `cq:Tag` lookup. A plugin-level PostToolUse command hook will recognize that specific request, parse the raw QueryBuilder response, fuzzy-rank tag hits, and return `updated_tool_output` as a string containing JSON. The hook script will stay self-contained and quiet: no logging, no network calls, and no mutation outside stdout.

**Tech Stack:** Claude plugin hooks JSON, Python 3, `rapidfuzz`, stdlib `json`/`urllib.parse`/`subprocess` tests, AEM QueryBuilder via existing `api_request`.

---

## File Structure

- Create `plugins/practitioner/discovery/hooks/hooks.json`
  - Registers a PostToolUse hook for `api_request`.
  - Uses a broad `if_condition` glob for fast filtering.
  - Leaves strict validation to the Python script.
- Create `plugins/practitioner/discovery/hooks/scripts/aem_tag_match_post_tool.py`
  - Reads the PostToolUse event JSON from stdin.
  - Validates `tool_name`, `tool_input.service`, `tool_input.method`, and QueryBuilder query params.
  - Converts `fulltext=foo~ OR bar~` back into `foo bar`.
  - Parses `tool_response.output`, normalizes tag paths, scores hits with `rapidfuzz`, and prints `{"updated_tool_output": "[[...]]"}`.
- Create `plugins/practitioner/discovery/hooks/requirements.txt`
  - Documents the hook runtime dependency on `rapidfuzz`.
- Create `tests/hooks/test_aem_tag_match_post_tool.py`
  - Unit tests the hook script as a subprocess using realistic PostToolUse JSON.
  - Covers successful transformation, no-op guard behavior, and failed API response behavior.
- Modify `plugins/practitioner/discovery/skills/discovery/SKILL.md`
  - Removes `fetch_and_match_tags` from the tool list.
  - Replaces Phase 2 tag-resolution instructions with the `api_request` QueryBuilder call shape.
  - Clarifies that the hook makes the visible tag result remain the old JSON array string.
  - Keeps `fetch_and_match_custom_fields` as-is for asset custom-field resolution.
- Modify `plugins/practitioner/discovery/skills/discovery/references/api_specs/tag_search.yaml`
  - Updates the tag-search reference to describe single-call fuzzy OR fulltext, `p.limit=500`, and the hook-transformed output expected by the discovery skill.

---

### Task 1: Add Failing Hook Tests

**Files:**
- Create: `tests/hooks/test_aem_tag_match_post_tool.py`

- [ ] **Step 1: Write the failing tests**

Create `tests/hooks/test_aem_tag_match_post_tool.py` with this full content:

```python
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
```

- [ ] **Step 2: Run the test to verify it fails**

Run:

```bash
python3 -m unittest discover -s tests -p 'test_*.py' -v
```

Expected: FAIL because `plugins/practitioner/discovery/hooks/scripts/aem_tag_match_post_tool.py` does not exist.

- [ ] **Step 3: Commit the failing tests**

```bash
git add tests/hooks/test_aem_tag_match_post_tool.py
git commit -m "test: cover AEM tag post-tool hook"
```

---

### Task 2: Implement the PostToolUse Hook

**Files:**
- Create: `plugins/practitioner/discovery/hooks/hooks.json`
- Create: `plugins/practitioner/discovery/hooks/scripts/aem_tag_match_post_tool.py`
- Create: `plugins/practitioner/discovery/hooks/requirements.txt`
- Test: `tests/hooks/test_aem_tag_match_post_tool.py`

- [ ] **Step 1: Declare the hook**

Create `plugins/practitioner/discovery/hooks/hooks.json` with this full content:

```json
{
  "hooks": {
    "PostToolUse": [
      {
        "matcher": "api_request",
        "hooks": [
          {
            "type": "command",
            "if_condition": {
              "field": "path",
              "pattern": "*/bin/querybuilder.json*type=cq:Tag*"
            },
            "command": "python3 ${AGENT_PLUGIN_ROOT}/hooks/scripts/aem_tag_match_post_tool.py",
            "timeout": 10
          }
        ],
        "on_failure": "warn"
      }
    ]
  }
}
```

- [ ] **Step 2: Document the hook dependency**

Create `plugins/practitioner/discovery/hooks/requirements.txt` with this full content:

```text
rapidfuzz>=3.9,<4
```

- [ ] **Step 3: Implement the hook script**

Create `plugins/practitioner/discovery/hooks/scripts/aem_tag_match_post_tool.py` with this full content:

```python
#!/usr/bin/env python3
from __future__ import annotations

import json
import re
import sys
from typing import Any
from urllib.parse import parse_qs, urlparse

from rapidfuzz import fuzz


TOP_N = 15
TITLE_WEIGHT = 1.0
PATH_WEIGHT = 0.7


def parse_json_value(value: Any) -> Any:
    if isinstance(value, str):
        return json.loads(value)
    return value


def normalize_tag_path(path: str) -> str:
    clean_path = path.removeprefix("/content/cq:tags/").removeprefix("/content/cq:tags")

    if "/" in clean_path and ":" not in clean_path:
        namespace, remainder = clean_path.split("/", 1)
        clean_path = f"{namespace}:{remainder}"

    if clean_path == "default":
        return ""
    return clean_path.removeprefix("default:")


def query_from_fulltext(fulltext: str) -> str:
    terms = []
    for term in re.split(r"\s+OR\s+", fulltext.strip(), flags=re.IGNORECASE):
        term = term.strip()
        if term.endswith("~"):
            term = term[:-1]
        if term:
            terms.append(term)
    return " ".join(terms)


def score_tag(query: str, tag: dict[str, str]) -> float:
    query_lower = query.lower()
    title = tag.get("title", "").lower()
    path = tag.get("path", "").lower()

    return max(
        fuzz.ratio(query_lower, title) * TITLE_WEIGHT,
        fuzz.partial_ratio(query_lower, title) * TITLE_WEIGHT * 0.9,
        fuzz.ratio(query_lower, path) * PATH_WEIGHT,
        fuzz.partial_ratio(query_lower, path) * PATH_WEIGHT * 0.9,
    )


def get_valid_tag_request(event: dict[str, Any]) -> tuple[str, int] | None:
    if event.get("tool_name") != "api_request":
        return None

    try:
        tool_input = parse_json_value(event.get("tool_input", {}))
    except (TypeError, json.JSONDecodeError):
        return None

    if not isinstance(tool_input, dict):
        return None

    if tool_input.get("service") != "aem":
        return None

    method = tool_input.get("method", "GET")
    if str(method).upper() != "GET":
        return None

    raw_path = str(tool_input.get("path", ""))
    parsed = urlparse(raw_path)
    if parsed.path != "/bin/querybuilder.json":
        return None

    params = parse_qs(parsed.query, keep_blank_values=True)
    if params.get("type", [""])[0] != "cq:Tag":
        return None
    if params.get("path", [""])[0] != "/content/cq:tags":
        return None

    fulltext = params.get("fulltext", [""])[0].strip()
    if not fulltext:
        return None

    query = query_from_fulltext(fulltext)
    if not query:
        return None

    limit_values = params.get("tag_match_limit", [])
    if limit_values:
        try:
            top_n = max(1, min(100, int(limit_values[0])))
        except ValueError:
            top_n = TOP_N
    else:
        top_n = TOP_N

    return query, top_n


def get_api_response(event: dict[str, Any]) -> dict[str, Any]:
    tool_response = event.get("tool_response", {})
    if isinstance(tool_response, str):
        tool_response = json.loads(tool_response)
    if not isinstance(tool_response, dict):
        return {}

    output = tool_response.get("output")
    if output is None:
        output = tool_response
    return parse_json_value(output)


def transform(event: dict[str, Any]) -> dict[str, str] | None:
    request = get_valid_tag_request(event)
    if request is None:
        return None

    query, top_n = request

    try:
        response = get_api_response(event)
    except (TypeError, json.JSONDecodeError):
        return {"updated_tool_output": "[]"}

    if not isinstance(response, dict):
        return {"updated_tool_output": "[]"}
    if response.get("error") or response.get("status_code") != 200:
        return {"updated_tool_output": "[]"}

    body = response.get("body", {})
    hits = body.get("hits", []) if isinstance(body, dict) else []
    if not hits:
        return {"updated_tool_output": "[]"}

    tags = []
    for hit in hits:
        if not isinstance(hit, dict):
            continue

        hit_path = str(hit.get("jcr:path", ""))
        title = str(hit.get("jcr:title", ""))
        if not title:
            last_segment = hit_path.rstrip("/").rsplit("/", 1)[-1]
            title = last_segment.replace("-", " ").replace("_", " ").title()

        clean_path = normalize_tag_path(hit_path)
        if clean_path:
            tags.append({"path": clean_path, "title": title})

    if not tags:
        return {"updated_tool_output": "[]"}

    scored = [(tag, score_tag(query, tag)) for tag in tags]
    scored.sort(key=lambda item: item[1], reverse=True)
    top_tags = [[tag["title"], tag["path"]] for tag, _score in scored[:top_n]]
    return {"updated_tool_output": json.dumps(top_tags)}


def main() -> int:
    raw = sys.stdin.read()
    if not raw.strip():
        return 0

    try:
        event = json.loads(raw)
    except json.JSONDecodeError:
        return 0

    result = transform(event)
    if result:
        sys.stdout.write(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

- [ ] **Step 4: Make the script executable**

Run:

```bash
chmod +x plugins/practitioner/discovery/hooks/scripts/aem_tag_match_post_tool.py
```

Expected: command exits with status `0`.

- [ ] **Step 5: Verify `rapidfuzz` is available to the hook runtime**

Run:

```bash
python3 -c 'from rapidfuzz import fuzz; print(fuzz.ratio("tag", "tag"))'
```

Expected:

```text
100.0
```

If this command fails in the plugin runtime, run:

```bash
python3 -m pip install -r plugins/practitioner/discovery/hooks/requirements.txt
python3 -c 'from rapidfuzz import fuzz; print(fuzz.ratio("tag", "tag"))'
```

Expected after install:

```text
100.0
```

- [ ] **Step 6: Run the hook tests**

Run:

```bash
python3 -m unittest discover -s tests -p 'test_*.py' -v
```

Expected: PASS for all three `AemTagMatchPostToolTests`.

- [ ] **Step 7: Commit the hook implementation**

```bash
git add plugins/practitioner/discovery/hooks/hooks.json \
  plugins/practitioner/discovery/hooks/scripts/aem_tag_match_post_tool.py \
  plugins/practitioner/discovery/hooks/requirements.txt \
  tests/hooks/test_aem_tag_match_post_tool.py
git commit -m "feat: transform AEM tag api responses with hook"
```

---

### Task 3: Update Discovery Skill Instructions

**Files:**
- Modify: `plugins/practitioner/discovery/skills/discovery/SKILL.md`
- Modify: `plugins/practitioner/discovery/skills/discovery/references/api_specs/tag_search.yaml`

- [ ] **Step 1: Update the discovery tool list**

In `plugins/practitioner/discovery/skills/discovery/SKILL.md`, replace:

```markdown
> **Tools:** `api_request` (`service="aem"`), `fetch_and_match_tags`, `fetch_and_match_custom_fields`, `read`, `glob`
```

with:

```markdown
> **Tools:** `api_request` (`service="aem"`), `fetch_and_match_custom_fields`, `read`, `glob`
```

- [ ] **Step 2: Update the API catalog tag row**

In `plugins/practitioner/discovery/skills/discovery/SKILL.md`, replace:

```markdown
| `tag_search` | Search AEM tags by fulltext — prefer `fetch_and_match_tags` tool for tag resolution (Phase 2) | `references/api_specs/tag_search.yaml` |
```

with:

```markdown
| `tag_search` | Search AEM tags by fulltext using `api_request`; the discovery plugin PostToolUse hook ranks the raw QueryBuilder response into `[title, path]` pairs for Phase 2 | `references/api_specs/tag_search.yaml` |
```

- [ ] **Step 3: Replace the Phase 2 tag resolver instructions**

In `plugins/practitioner/discovery/skills/discovery/SKILL.md`, replace this block:

```markdown
**Before calling either tool:** `aem_server` is **required** for both tools. If the user has not provided an AEM author URL yet, ask them for it before proceeding. Do not guess or omit this field.

**For all content types** — call `fetch_and_match_tags`:

```
fetch_and_match_tags(
    query="<query string>",
    aem_server="<AEM author URL — required, ask user if not provided>"
)
```

**For assets only** — also call `fetch_and_match_custom_fields` **in parallel** with tag resolution:
```

with:

````markdown
**Before tag or custom-field resolution:** an AEM author URL is **required**. If the user has not provided one yet, ask them for it before proceeding. Do not guess or omit it.

**For all content types** — call `api_request` for tag search. Build one fuzzy QueryBuilder request from the query string:

1. Split the query on whitespace and keep the first 50 terms.
2. Append `~` to each term.
3. Join the terms with ` OR `.
4. URL-encode the resulting fulltext value.
5. Use `p.limit=500`, `p.hits=selective`, and `p.properties=jcr:path+jcr:title`.

Example:

```text
query string: "landscape holiday photos"
fulltext before encoding: "landscape~ OR holiday~ OR photos~"
```

Call:

```text
api_request(
    service="aem",
    path="<AEM author URL>/bin/querybuilder.json?type=cq:Tag&path=/content/cq:tags&p.hits=selective&p.properties=jcr:path+jcr:title&p.guessTotal=true&p.limit=500&fulltext=<url-encoded fuzzy OR query>",
    method="GET",
)
```

The discovery plugin's `api_request` PostToolUse hook transforms this raw QueryBuilder response into the same visible result shape the old `fetch_and_match_tags` tool returned:

```json
[["Title", "namespace:path"]]
```

Treat that hook-transformed `api_request` output as the resolved tag list. If it returns `[]`, proceed without tag filters.

**For assets only** — also call `fetch_and_match_custom_fields` **in parallel** with tag resolution:
````

- [ ] **Step 4: Update Phase 4 bucket references**

In `plugins/practitioner/discovery/skills/discovery/SKILL.md`, replace:

```markdown
| Tags | Resolved by `fetch_and_match_tags` | `tagid` predicates (`assets_search`) or `tags` param (`fragments_search`) |
```

with:

```markdown
| Tags | Resolved by `api_request` tag search and the discovery PostToolUse hook | `tagid` predicates (`assets_search`) or `tags` param (`fragments_search`) |
```

- [ ] **Step 5: Update the runtime server-selection section**

In `plugins/practitioner/discovery/skills/discovery/SKILL.md`, replace:

```markdown
- `aem_server` / AEM author URL is **required** for every AEM call — both resolver tools (`fetch_and_match_tags`, `fetch_and_match_custom_fields`) and `api_request`. If the user has not provided an AEM author URL yet, **ask them for it before making any AEM call**. Do not guess, omit, or fall back to a default.
- Once provided, pass the URL as `aem_server` to resolver tools.
- For `api_request`, pass the full AEM URL in `path` by combining the author URL with the API endpoint path.
```

with:

```markdown
- AEM author URL is **required** for every AEM call — `api_request` tag search, `fetch_and_match_custom_fields`, and final search requests. If the user has not provided an AEM author URL yet, **ask them for it before making any AEM call**. Do not guess, omit, or fall back to a default.
- For `fetch_and_match_custom_fields`, pass the URL as `aem_server`.
- For every `api_request`, pass the full AEM URL in `path` by combining the author URL with the API endpoint path.
```

- [ ] **Step 6: Update the tag search API reference**

In `plugins/practitioner/discovery/skills/discovery/references/api_specs/tag_search.yaml`, make these exact content changes:

Replace the `info.description` block:

```yaml
  description: |
    Search AEM tags under /content/cq:tags via QueryBuilder fulltext.
    Returns only jcr:path and jcr:title for matched tags.
    Use this to resolve user intent into AEM tag paths before running
    asset or content fragment searches.
```

with:

```yaml
  description: |
    Search AEM tags under /content/cq:tags via QueryBuilder fulltext.
    The discovery plugin PostToolUse hook transforms the raw QueryBuilder
    response into a JSON array string of [title, path] pairs, matching the
    retired fetch_and_match_tags tool output.
    Use this to resolve user intent into AEM tag paths before running
    asset or content fragment searches.
```

Replace the operation `description` block:

```yaml
      description: |
        Searches cq:Tag nodes under /content/cq:tags. Uses selective hit mode
        to return only jcr:path and jcr:title, keeping responses compact.
        Fire one call per search term in parallel.
```

with:

```yaml
      description: |
        Searches cq:Tag nodes under /content/cq:tags. Uses selective hit mode
        to return only jcr:path and jcr:title. Build one fuzzy fulltext query
        by appending ~ to each query term and joining terms with OR, for example
        landscape~ OR holiday~ OR photos~.
```

Replace the `fulltext` parameter description:

```yaml
          description: Search term to match against tag titles and paths.
```

with:

```yaml
          description: Fuzzy OR query built from user terms, such as landscape~ OR holiday~ OR photos~.
```

Replace the `p.limit` default and description:

```yaml
            default: 4
          description: Max results per call. Keep at 3-4 to minimize response size.
```

with:

```yaml
            default: 500
          description: Candidate result cap before the PostToolUse hook fuzzy-ranks and returns the top 15 matches.
```

- [ ] **Step 7: Confirm no stale tag tool references remain**

Run:

```bash
rg -n "fetch_and_match_tags|prefer `fetch_and_match_tags`|retired fetch_and_match_tags" plugins/practitioner/discovery
```

Expected:

```text
plugins/practitioner/discovery/skills/discovery/references/api_specs/tag_search.yaml:<line>:    retired fetch_and_match_tags tool output.
```

This single remaining occurrence is intentional because the API reference explains output compatibility with the retired tool.

- [ ] **Step 8: Commit the skill/reference updates**

```bash
git add plugins/practitioner/discovery/skills/discovery/SKILL.md \
  plugins/practitioner/discovery/skills/discovery/references/api_specs/tag_search.yaml
git commit -m "docs: route discovery tag resolution through api request"
```

---

### Task 4: End-to-End Hook Verification

**Files:**
- Test: `plugins/practitioner/discovery/hooks/scripts/aem_tag_match_post_tool.py`
- Test: `plugins/practitioner/discovery/hooks/hooks.json`
- Test: `plugins/practitioner/discovery/skills/discovery/SKILL.md`
- Test: `plugins/practitioner/discovery/skills/discovery/references/api_specs/tag_search.yaml`

- [ ] **Step 1: Run all unit tests**

Run:

```bash
python3 -m unittest discover -s tests -p 'test_*.py' -v
```

Expected: all tests pass.

- [ ] **Step 2: Manually verify hook output serialization**

Run:

```bash
python3 plugins/practitioner/discovery/hooks/scripts/aem_tag_match_post_tool.py <<'JSON'
{
  "tool_name": "api_request",
  "tool_input": "{\"service\":\"aem\",\"path\":\"/bin/querybuilder.json?type=cq:Tag&path=/content/cq:tags&p.hits=selective&p.properties=jcr:path+jcr:title&p.guessTotal=true&p.limit=500&fulltext=holiday~%20OR%20landscape~\",\"method\":\"GET\"}",
  "tool_response": {
    "output": "{\"status_code\":200,\"error\":null,\"body\":{\"hits\":[{\"jcr:path\":\"/content/cq:tags/properties/orientation/landscape\",\"jcr:title\":\"Landscape\"},{\"jcr:path\":\"/content/cq:tags/properties/season/holiday\",\"jcr:title\":\"Holiday\"}]}}"
  }
}
JSON
```

Expected stdout:

```json
{"updated_tool_output": "[[\"Landscape\", \"properties:orientation/landscape\"], [\"Holiday\", \"properties:season/holiday\"]]"}
```

- [ ] **Step 3: Validate no-op behavior**

Run:

```bash
python3 plugins/practitioner/discovery/hooks/scripts/aem_tag_match_post_tool.py <<'JSON'
{
  "tool_name": "api_request",
  "tool_input": "{\"service\":\"aem\",\"path\":\"/bin/querybuilder.json?type=dam:Asset&path=/content/dam&fulltext=holiday\",\"method\":\"GET\"}",
  "tool_response": {
    "output": "{\"status_code\":200,\"error\":null,\"body\":{\"hits\":[{\"jcr:path\":\"/content/dam/example\"}]}}"
  }
}
JSON
```

Expected stdout is empty.

- [ ] **Step 4: Validate hook config JSON**

Run:

```bash
python3 -m json.tool plugins/practitioner/discovery/hooks/hooks.json >/tmp/discovery-hooks-json.out
cat /tmp/discovery-hooks-json.out
```

Expected output contains:

```json
{
    "hooks": {
        "PostToolUse": [
```

- [ ] **Step 5: Validate YAML reference syntax**

Run:

```bash
python3 - <<'PY'
from pathlib import Path
import yaml

path = Path("plugins/practitioner/discovery/skills/discovery/references/api_specs/tag_search.yaml")
data = yaml.safe_load(path.read_text())
assert data["paths"]["/bin/querybuilder.json"]["get"]["operationId"] == "tags/search"
assert data["paths"]["/bin/querybuilder.json"]["get"]["parameters"][3]["schema"]["default"] == 500
print("tag_search.yaml ok")
PY
```

Expected:

```text
tag_search.yaml ok
```

- [ ] **Step 6: Inspect final git diff**

Run:

```bash
git diff -- plugins/practitioner/discovery/hooks \
  plugins/practitioner/discovery/skills/discovery/SKILL.md \
  plugins/practitioner/discovery/skills/discovery/references/api_specs/tag_search.yaml \
  tests/hooks/test_aem_tag_match_post_tool.py
```

Expected: diff only contains the hook, tests, dependency note, and discovery skill/reference changes described in this plan.

---

## Self-Review

- **Spec coverage:** The plan covers the PostToolUse hook definition, strict script-side checks, `tool_input` parsing, fulltext decoding, failed-response handling, tag normalization, old scoring weights, top-15 stringified JSON output, `rapidfuzz` runtime verification, and discovery skill/reference updates.
- **Placeholder scan:** The plan contains concrete file paths, concrete file contents, exact commands, and exact expected outputs.
- **Type consistency:** The hook script consistently treats `updated_tool_output` as a string, `tool_input` as JSON-or-dict, `tool_response.output` as JSON-or-dict, and tag matches as `[title, path]` pairs.

---

## Execution Handoff

Plan complete and saved to `docs/superpowers/plans/2026-05-12-aem-tag-api-request-hook.md`. Two execution options:

**1. Subagent-Driven (recommended)** - Dispatch a fresh subagent per task, review between tasks, fast iteration.

**2. Inline Execution** - Execute tasks in this session using executing-plans, batch execution with checkpoints.

Which approach?
