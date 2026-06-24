# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What This Repo Is

AO (Agent Orchestrator) plugin extensions for Adobe Experience Manager (AEM). Plugins let agents operate and troubleshoot AEM Cloud Manager and AEM Cloud Service through their public APIs. Built on the AO Harness plugin architecture.

There are two plugin types:
- **System plugins** (`plugins/system/`) — API reference docs consumed by practitioner plugins (no user-facing workflows, no scripts).
- **Practitioner plugins** (`plugins/practitioner/`) — implement user-facing workflows, may include Python scripts and hooks.

## Running Tests

Tests live in `tests/hooks/` and invoke hook scripts as subprocesses. Install the hook's dependency first:

```sh
pip install rapidfuzz
# or
pip install -r plugins/practitioner/discovery/hooks/requirements.txt
```

Run all tests:
```sh
python -m pytest tests/
```

Run a single test file:
```sh
python -m pytest tests/hooks/test_aem_tag_match_post_tool.py
```

Run a single test case:
```sh
python -m pytest tests/hooks/test_aem_tag_match_post_tool.py::AemTagMatchPostToolTests::test_transforms_querybuilder_hits_into_ranked_json_array_string
```

There is no build step — this is a pure-Python + Markdown project.

## Key Architecture Concepts

### Plugin manifest and marketplace

`.claude-plugin/marketplace.json` is the master catalog listing all plugins in the repo. Each plugin also has its own `.claude-plugin/plugin.json` with `name`, `description`, `version`, and optionally `dependencies.system` (for practitioner plugins that depend on system plugins).

When adding a plugin, register it in both `plugin.json` and `marketplace.json`.

### Skills

Every plugin exposes one or more skills under `skills/<skill-name>/SKILL.md`. The SKILL.md has two parts:
- YAML frontmatter: `name`, `description`, `apis`, `metadata` (version, lifecycle, dependencies.skills).
- Markdown body: the full system prompt and workflow the agent follows at runtime.

`lifecycle: experimental` is required for all new skills.

Skills can reference supporting files that the agent reads on demand:
- `references/` — domain docs and API specs the skill reads via `read` / `glob` / `grep`.
- `scripts/` — Python CLI tools the agent invokes via `execute_code`; must accept CLI args via `argparse`, write JSON to stdout (`{"success": true, ...}` or `{"success": false, "error": "..."}`), exit 1 on failure, never hardcode credentials.
- `evals/evals.json` — behavioral test cases (required for every skill).

### PostToolUse hooks (discovery plugin only)

The `discovery` plugin registers `PostToolUse` hooks in `hooks/hooks.json`. These intercept `api_request` calls matching URL patterns and transform the raw AEM API response before it reaches the agent:

- `aem_tag_match_post_tool.py` — intercepts QueryBuilder tag searches, fuzzy-ranks returned tags against query terms, outputs `[["Title", "namespace:path"]]`.
- `aem_custom_field_match_post_tool.py` — intercepts custom metadata schema and searchable-properties calls, fuzzy-ranks fields, outputs normalized objects with `jcr_path`, `fieldLabel`, `metaType`, and optional `fieldDescription`/`searchIndexed`.

Hooks read a JSON event from stdin (`tool_name`, `tool_input`, `tool_response`) and write `{"updated_tool_output": "..."}` to stdout (or nothing, to pass through unchanged).

### Skill dependency chain

Practitioner plugins declare runtime skill dependencies in SKILL.md frontmatter (`dependencies.skills`) so the harness can load them. For example:

- `aem-pipeline-troubleshooter` → `cloud-manager-api`, `aem-failure-diagnostician`, `aem-fix-applier`
- `aem-cloud-manager-ops` / `aem-release-management` → declared via `plugin.json` `dependencies.system`

### Evals

`evals/evals.json` format:
```json
{
  "skill_name": "my-skill",
  "evals": [
    {
      "id": 1,
      "prompt": "User input",
      "expected_output": "High-level expected behavior",
      "files": [],
      "expectations": ["Specific observable behaviors"]
    }
  ]
}
```

Run evals from Claude Code: `/skill-creator run evals for <skill-name>`

## Adding a Plugin

1. Create `plugins/<type>/<plugin-name>/.claude-plugin/plugin.json`.
2. Add skills under `skills/<skill-name>/SKILL.md` with `lifecycle: experimental`.
3. Add `evals/evals.json` to each skill.
4. Register in `.claude-plugin/marketplace.json`.

## Claude Code Installation

```sh
/plugin marketplace add Adobe-AEM-Foundation/aem-aia-extensions
/plugin install aem-cloud-manager-ops@aem-aia-extensions
```

Use `/skill-creator` to scaffold new skills interactively.
