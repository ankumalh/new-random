---
service: aem
title: AEM Workflow REST API (Author)
version: 0.1.0
base_path: 
---

# AEM Workflow REST API (Author)

Read-only endpoints on an AEM **author** instance (AEM as a Cloud Service, AMS, or on-prem —
identical) for the Granite Workflow engine: workflow instances, workflow models, the current
user's inbox, and work
items. All calls use `api_request` with `service="aem"`.

## Base host

Unlike the Cloud Manager service, there is no fixed host — you pass the **full HTTPS
author origin in `path`**. The origin can be **any AEM author instance** — AEM as a Cloud
Service (`https://author-p137-e1404.adobeaemcloud.com`), AMS (`https://…adobecqms.net`), or
on-prem — the Granite Workflow endpoints below are identical across all three. **Do not
restrict by hostname**; the injected auth is the real gate (a host that doesn't accept the
identity returns 401/403). The practitioner skill resolves or is given which author origin to
use before calling. Normalize it: prepend `https://` if only a host is given; strip trailing `/`.

## Usage

```
api_request(
    service="aem",
    path="https://<author-host>/var/workflow/instances.json",
    method="GET",
)
```

**Auto-injected headers** (never include): `Authorization`, `x-api-key`,
`x-gw-ims-org-id`, `x-sandbox-name`, `x-gw-ims-user-id`, `Content-Type`, `Accept`. The
user's IMS bearer is injected automatically for `service="aem"`.

## Endpoints

| # | Purpose | Method | Path (append to author origin) |
|---|---------|--------|--------------------------------|
| 1 | List all workflow instances | GET | `/var/workflow/instances.json` |
| 2 | List instances by state | GET | `/var/workflow/instances.{STATE}.json` |
| 3 | Workflow instance detail | GET | `<instancePath>.json` |
| 4 | List workflow models | GET | `/var/workflow/models.json` |
| 5 | Current user's inbox | GET | `/bin/workflow/inbox.json` |
| 6 | Work-item detail | GET | `<workItemPath>.json` |

### 1 & 2 — Workflow instances

`{STATE}` is one of `RUNNING`, `COMPLETED`, `SUSPENDED`, `ABORTED` (uppercase). Omit the
state segment (endpoint 1) to list every instance regardless of state. The response lists
instances, each carrying a `uri` (its JCR path) used for endpoint 3.

```
api_request(service="aem", path="https://<author-host>/var/workflow/instances.RUNNING.json", method="GET")
```

### 3 — Instance detail

Take the instance `uri` (JCR path) and append `.json` if it does not already end in
`.json`. Returns the instance detail, including:

- `id` — the instance JCR path
- `state` — `RUNNING` / `COMPLETED` / `SUSPENDED` / `ABORTED`
- `initiator` — the user who started the workflow
- `startTime` — when it started (human-readable string)
- `model` — the workflow model path (e.g. `/var/workflow/models/FailWF`)
- `payloadType` (e.g. `JCR_PATH`) and `payload` (the content path it acts on)
- `workItems[]` — each with an `id` (the work-item JCR path, used for endpoint 6) and a
  `node` id. The **current step** is the active work item's `node` — it is a node identifier
  (e.g. `node1`), not a human-friendly step title.

```
api_request(service="aem", path="https://<author-host>/etc/workflow/instances/server0/2024-01-01/model_1.json", method="GET")
```

### 4 — Workflow models

Lists the workflow models available on the instance.

```
api_request(service="aem", path="https://<author-host>/var/workflow/models.json", method="GET")
```

### 5 — Inbox

Returns the **authenticated user's** active inbox items (including items assigned to the
user's groups). No user parameter — scope comes from the injected identity.

**The inbox is a mixed list, not just workflow work items.** Each item has a `type`:

- `type": "WorkItem"` — a workflow step. Its `uri` is an **absolute JCR path**
  (`/var/workflow/instances/.../workItems/...`) that is valid for endpoint 6. When the step
  has failed, its `comment` carries the failure message.
- `type": "Task"` — a Granite task, **not** a workflow step. Its `uri` is a **relative
  identifier** (e.g. `66067620-…/2026-07-03/granitetask_test0`), **not** a `/var/workflow`
  path — do **not** feed it to endpoint 6.

Other useful per-item fields: `currentAssignee`, `payloadType`, `payload`, `comment`, and
`*_xss` mirror fields (HTML-escaped copies — prefer the plain field for logic, the `_xss`
field only if you need pre-escaped output).

```
api_request(service="aem", path="https://<author-host>/bin/workflow/inbox.json", method="GET")
```

### 6 — Work-item detail

Only valid for inbox entries with `type": "WorkItem"` — take that item's **absolute** JCR
`uri` and append `.json` if missing. (Do not call this on `Task` items; their relative `uri`
is not a workflow work-item path.) Returns the work item, including failure information for
failed steps under `properties[]`:

- `failureMessage` — the failure summary (e.g. `Process implementation not found: …`)
- `failureStack` — the full `WorkflowException` stack trace
- `failedNodeTitle` — the human-friendly title of the step that failed (e.g. `Boom`)

Also returns `instance` (its workflow instance path, for the endpoint-3 join), `model`,
`payload`, and `routes[]` (the routes a human could pick — informational only; this is a
read-only reference and there is no endpoint to select a route).

```
api_request(service="aem", path="https://<author-host><workItemPath>.json", method="GET")
```

## Error handling

| Status | Meaning | Action |
|--------|---------|--------|
| 200–299 | Success | Parse `body` (JSON) |
| 401 | Bearer missing/expired or not valid for this author env | Re-authenticate the session |
| 403 | No access to this author instance or resource | Verify the user's AEM permissions |
| 404 | Instance / work item / path not found | Verify the path (and that `.json` is appended) |
| 5xx | Server error | Retry once; if persistent, report plainly |

## Notes

- Paths for detail endpoints (3, 6) are JCR paths taken verbatim from list responses —
  do not rewrite them; only append `.json` if absent. This holds for instance `uri`s and for
  `WorkItem` inbox `uri`s (both absolute). It does **not** hold for `Task` inbox items, whose
  `uri` is a relative identifier — never append `.json` and GET a `Task` uri as a work item.
- These endpoints are **read-only**. There are intentionally no mutating endpoints
  documented here (complete/advance/suspend/resume/abort/terminate). Adding the future
  Agentic Inbox `radar.json` / `action.json` endpoints is a later, additive change.
