# Creating a New Plugin

How to add a new plugin to this repository and register it in the marketplace.

## Directory Structure

Create the following structure under `plugins/practitioner/` (or `plugins/system/` for system-level plugins):

```
plugins/practitioner/<plugin-name>/
  .claude-plugin/
    plugin.json
  skills/
    <skill-name>/
      SKILL.md
      references/          # optional — API specs, docs, etc.
```

## Steps

### 1. Create `plugin.json`

```json
{
  "name": "<plugin-name>",
  "description": "One-line description of what the plugin does",
  "version": "1.0.0"
}
```

Place this at `plugins/practitioner/<plugin-name>/.claude-plugin/plugin.json`.

### 2. Create `SKILL.md`

Every skill needs a `SKILL.md` with YAML frontmatter. New skills must include `lifecycle: experimental`:

```yaml
---
name: <skill-name>
description: >
  What this skill does and when to use it.
metadata:
  version: "1.0.0"
  lifecycle: experimental
---

# Skill Title

Instructions the agent follows when this skill is invoked.
```

Place this at `plugins/practitioner/<plugin-name>/skills/<skill-name>/SKILL.md`.

A plugin can contain multiple skills — each in its own subdirectory under `skills/`.

### 3. Register in `marketplace.json`

Add an entry to `.claude-plugin/marketplace.json` in the root of the repo:

```json
{
  "name": "<plugin-name>",
  "source": "./plugins/practitioner/<plugin-name>",
  "description": "Same description as plugin.json",
  "version": "1.0.0",
  "author": { "name": "Adobe Experience Platform" }
}
```

If your plugin depends on system plugins, declare them:

```json
{
  "name": "<plugin-name>",
  "source": "./plugins/practitioner/<plugin-name>",
  "description": "...",
  "version": "1.0.0",
  "author": { "name": "Adobe Experience Platform" },
  "dependencies": { "system": ["dx-api", "knowledge-graph"] }
}
```

### 4. Update the repo README (optional)

Add your plugin to the list in the root `README.md` under the appropriate section (system or practitioner).

## Installation

Once registered, the plugin can be installed via:

**Agent Platform (AO):** Available automatically in Settings > Plugins.

**Claude Code:**
```sh
/plugin install <plugin-name>@aia-extensions
```

## References

- [Plugin development guide](https://github.com/Adobe-Experience-Platform/ao/blob/main/docs/public/site/plugin-development.md)
- [Claude Code plugin authoring](https://code.claude.com/docs/en/plugins)
- [AO Harness extensions docs](https://aep-ao.pages.adobeitc.com/extensions/#example-aia-extensions)
