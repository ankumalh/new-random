---
service: aem
title: AEM Workflow REST API (Author)
version: 0.1.0
base_path: 
---

# AEM Workflow REST API (Author)

Read-only endpoints on an AEM as a Cloud Service **author** instance for the Granite
Workflow engine: workflow instances, workflow models, the current user's inbox, and work
items. All calls use `api_request` with `service="aem"`.

## Base host

Unlike the Cloud Manager service, there is no fixed host — you pass the **full HTTPS
author origin in `path`**, e.g. `https://author-p137-e1404.adobeaemcloud.com`. The
practitioner skill resolves which author origin to use before calling. Normalize it:
prepend `https://` if only a host is given; strip trailing `/`.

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
`.json`. Returns the instance's model, state, payload, and work items.

```
api_request(service="aem", path="https://<author-host>/etc/workflow/instances/server0/2024-01-01/model_1.json", method="GET")
```

### 4 — Workflow models

Lists the workflow models available on the instance.

```
api_request(service="aem", path="https://<author-host>/var/workflow/models.json", method="GET")
```

### 5 — Inbox

Returns the **authenticated user's** active work items. No user parameter — scope comes
from the injected identity. Each item carries a work-item path used for endpoint 6.

```
api_request(service="aem", path="https://<author-host>/bin/workflow/inbox.json", method="GET")
```

### 6 — Work-item detail

Take the work-item path and append `.json` if missing. Returns the work item including
failure information for failed steps.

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
  do not rewrite them; only append `.json` if absent.
- These endpoints are **read-only**. There are intentionally no mutating endpoints
  documented here (complete/advance/suspend/resume/abort/terminate). Adding the future
  Agentic Inbox `radar.json` / `action.json` endpoints is a later, additive change.
