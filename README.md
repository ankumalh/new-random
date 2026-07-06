# AEM AIA Extensions

AO (Agent Orchestrator) plugin extensions for Adobe Experience Manager (AEM). These plugins let agents operate and troubleshoot AEM Cloud Manager and AEM Cloud Service through their public APIs. Built on the [AO Harness](https://github.com/Adobe-Experience-Platform/agent-platform) plugin architecture.

> **New to AO?** Follow the [Getting Started guide](https://aep-ao.pages.adobeitc.com/) to set up your environment and learn how to develop plugin skills on AO.

## Plugins

This repo ships two kinds of plugins: **system** plugins provide API reference docs consumed by other plugins, and **practitioner** plugins implement the user-facing workflows.

| Plugin | Type | What it does |
|--------|------|--------------|
| [`cloud-manager-api`](plugins/system/cloud-manager-api) | system | Adobe Cloud Manager API reference — programs, pipelines, executions, environments, repositories, branches |
| [`update-profile-api`](plugins/system/update-profile-api) | system | Update Profile API reference — quiet hours, update-free periods, update history, pauses, status, alerts, and code-freeze periods |
| [`aem-cloud-manager-ops`](plugins/practitioner/aem-cloud-manager-ops) | practitioner | Manage Cloud Manager programs, pipelines, and environments — list, inspect, trigger, configure, and troubleshoot via the CM API |
| [`aem-release-management`](plugins/practitioner/aem-release-management) | practitioner | Manage Cloud Manager release/update preferences — quiet hours and update-free periods, with code-freeze visibility |
| [`experience-replication`](plugins/practitioner/experience-replication) | practitioner | Troubleshoot AEM Cloud Service replication and content distribution — failures, queue/agent status, distribution health, and environment access |
| [`aem-pipeline-troubleshooter`](plugins/practitioner/aem-pipeline-troubleshooter) | practitioner | Diagnose failed Cloud Manager pipelines using logs and source code; propose code fixes and open a PR on approval |
| [`aem-workflow-api`](plugins/system/aem-workflow-api) | system | AEM Workflow REST API reference — workflow instances, models, inbox, and work items (read-only) |
| [`aem-workflow-ops`](plugins/practitioner/aem-workflow-ops) | practitioner | Inspect AEM workflows on an author instance — instances, models, inbox, and work-item details (read-only) |

Practitioner plugins depend on system plugins for API reference: `aem-cloud-manager-ops` → `cloud-manager-api`, `aem-release-management` → `update-profile-api`, `aem-pipeline-troubleshooter` → `cloud-manager-api`, and `aem-workflow-ops` → `aem-workflow-api` (and reuses `discovery`'s author-repository resolver).

## Repository Layout

```
aem-aia-extensions/
  .claude-plugin/
    marketplace.json            # Master catalog of all plugins in this repo
  plugins/
    system/                     # Foundational service plugins (API reference docs)
      cloud-manager-api/
      update-profile-api/
        .claude-plugin/
          plugin.json           # Plugin manifest: name, description, version
        skills/
          <skill-name>/
            SKILL.md            # Skill definition (YAML frontmatter + Markdown body)
            references/         # API docs and domain reference material
            evals/
              evals.json        # Behavioral test cases
    practitioner/               # Domain workflow plugins (multi-step, user-facing)
      aem-cloud-manager-ops/
      aem-release-management/
      experience-replication/
      aem-pipeline-troubleshooter/
        .claude-plugin/
          plugin.json           # Plugin manifest with dependencies on system plugins
        skills/
          <skill-name>/
            SKILL.md            # Skill definition
            references/         # Domain guides
            scripts/            # Python CLI tools (JSON output to stdout)
            templates/          # Domain object templates
            prompts/            # LLM prompt templates
            evals/
              evals.json        # Behavioral test cases
  docs/
    raw-requirements/           # PRDs, use cases, customer workflows
  tests/                        # End-to-end and integration tests
```

## Key Concepts

### Plugin Types

- **System plugins** provide foundational capabilities: API reference docs, data access layers, shared utilities. They are consumed by practitioner plugins via the `dependencies` field.
- **Practitioner plugins** implement domain workflows: multi-step processes that guide users through research, build, validate, and activate phases.

### Plugin Structure

Every plugin has:
- `.claude-plugin/plugin.json` -- Manifest with name, description, version, and optional dependencies
- `skills/<skill-name>/SKILL.md` -- The skill definition with YAML frontmatter (metadata) and Markdown body (system prompt and workflow)

A skill directory can optionally include:
- `references/` -- Domain docs, API specs, and guides the skill reads on demand
- `scripts/` -- Python CLI tools that output JSON to stdout
- `templates/` -- Domain object templates with placeholder values
- `prompts/` -- LLM prompt templates for sub-tasks
- `evals/evals.json` -- Behavioral test cases

### SKILL.md Frontmatter

```yaml
---
name: my-skill
description: |
  What: Brief description of what the skill does
  Why: Why it exists
  When: When to use it
metadata:
  version: "0.1.0"
  lifecycle: experimental
  dependencies:
    skills:
      - ref: other-skill
        required: true
apis:
  - service-name
databases:
  - db-name
---
```

- **lifecycle** must be `experimental` for all new skills. See the lifecycle policy below.
- **apis** lists the `api_request` service names the skill uses
- **databases** lists the `run_sql` database names the skill uses
- **dependencies.skills** declares skills this skill calls at runtime

### Evals

Every skill should have `evals/evals.json` with behavioral test cases:

```json
{
  "skill_name": "my-skill",
  "evals": [
    {
      "id": 1,
      "prompt": "User input to test",
      "expected_output": "High-level expected behavior",
      "files": [],
      "expectations": [
        "The skill reads references/some-doc.md first",
        "The skill calls api_request with the correct parameters",
        "The skill presents results in a formatted table"
      ]
    }
  ]
}
```

Run evals using Claude Code's built-in skill evaluator:
```sh
/skill-creator run evals for my-skill
```

### Script Conventions

All Python scripts in `scripts/` must follow these conventions:
- Accept CLI arguments via `argparse` (support `--help`)
- Output JSON to stdout
- Return `{"success": true, ...}` on success
- Return `{"success": false, "error": "..."}` on failure with `sys.exit(1)`
- Never hardcode credentials -- use environment variables

## Installation

### Agent Platform

Add skill sources in your manifest YAML:

```yaml
skills:
  sources:
    - name: cloud-manager-api
      source: path/to/aem-aia-extensions/plugins/system/cloud-manager-api/skills/cloud-manager-api
    - name: program-management
      source: path/to/aem-aia-extensions/plugins/practitioner/aem-cloud-manager-ops/skills/program-management
```

### Claude Code

```sh
/plugin marketplace add Adobe-AEM-Foundation/aem-aia-extensions
/plugin install aem-cloud-manager-ops@aem-aia-extensions
```

To auto-register for a project, add to `.claude/settings.json`:

```json
{
  "extraKnownMarketplaces": {
    "aem-aia-extensions": {
      "source": {
        "source": "github",
        "repo": "Adobe-AEM-Foundation/aem-aia-extensions"
      }
    }
  }
}
```

## Adding a Plugin

1. Decide the type: a **system** plugin (API reference) under `plugins/system/`, or a **practitioner** plugin (workflow) under `plugins/practitioner/`.
2. Create `<plugin>/.claude-plugin/plugin.json` with `name`, `description`, `version`, and (for practitioner plugins) `dependencies.system`.
3. Add one or more skills under `skills/<skill-name>/SKILL.md` following the frontmatter format above.
4. Register the plugin in `.claude-plugin/marketplace.json`.
5. Add `evals/evals.json` to each skill and run the evaluator before considering it ready.

## Experimental Skills Policy

All new skills must include `lifecycle: experimental` in their SKILL.md frontmatter metadata.

Skills go through several iterations before being considered stable. The lifecycle metadata makes it easy for teams packaging agents to determine which skills are ready for different audiences (internal testing, early engagement, GA).

## Building Skills

Use Claude Code's built-in skill creator to author new skills:

```sh
/skill-creator
```

This walks you through creating a well-structured SKILL.md.

## Related

- [Agent Platform / AO Harness](https://github.com/Adobe-Experience-Platform/agent-platform) -- The AO Harness that runs agents
- [Claude Code Plugins](https://code.claude.com/docs/en/plugins) -- Plugin authoring guide
- [Claude Code Plugin Marketplaces](https://code.claude.com/docs/en/plugin-marketplaces) -- Marketplace specification
- [Discover Plugins](https://code.claude.com/docs/en/discover-plugins) -- How to find and install plugins
