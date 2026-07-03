---
name: aem-workflow-api
description: >
  AEM Workflow REST API reference for an AEM AUTHOR instance (AEM as a Cloud Service, AMS, or
  on-prem — the Granite Workflow endpoints are identical; do not restrict by hostname). Provides
  endpoint documentation for workflow instances, workflow models, the user inbox, and work
  items — all read-only, called via the `api_request` tool with `service="aem"`. Use this
  skill to look up which AEM author workflow endpoint to call, understand its path and
  response shape, or make a direct workflow read. Referenced by the `aem-workflow-ops`
  practitioner skill. Do NOT use for Cloud Manager APIs (use cloud-manager-api) or AEM DAM
  asset search (use discovery).
apis:
  - aem
metadata:
  version: "0.1.0"
  lifecycle: experimental
---

# AEM Workflow REST API Reference

> **Tools available:** `api_request` for API calls, `read` / `glob` / `grep` for exploring docs.

## When to Use This Skill

**Use this skill when:**
- Looking up which AEM author workflow endpoint to use (instances, models, inbox, work items)
- Understanding an endpoint's path, path segments, or response shape
- Making a direct read call not wrapped by the `aem-workflow-ops` workflow skill

**Do NOT use for:**
- Cloud Manager APIs → `cloud-manager-api`
- AEM DAM asset search/browse → `discovery`
- Any mutating workflow operation — none exist here (read-only reference)

## API Reference Structure

```
aem-workflow-api/
└── references/
    └── workflow-api.md   # Service overview + all endpoints (instances, models, inbox, work items)
```

Only ~6 read-only GET endpoints, so they live in one consolidated file rather than one file
per operation.

## Making API Calls

```
api_request(
    service="aem",
    path="https://<author-host>/var/workflow/instances.json",
    method="GET",
)
```

- The **full HTTPS author origin goes in `path`** — there is no fixed host for `service="aem"`.
- **Auto-injected headers** (never include): `Authorization`, `x-api-key`, `x-gw-ims-org-id`,
  `x-sandbox-name`, `x-gw-ims-user-id`, `Content-Type`, `Accept`.

## Finding Endpoints

- Read the full reference: `read("references/workflow-api.md")`
- Search: `grep("inbox", "references/workflow-api.md")`

See [references/workflow-api.md](./references/workflow-api.md) for the endpoint table, path
rules (`.json` suffix, uppercase state segment), response notes, and error handling.
