---
name: cloud-manager-api
description: >
  Adobe Cloud Manager API reference and gateway. Provides endpoint documentation for
  programs, pipelines, pipeline executions, environments, repositories, branches,
  variables, and related resources (106 endpoints) with the `api_request` tool. Use
  this skill to look up Cloud Manager endpoints, understand request/response schemas,
  or make CM API calls. You can refer to this skill from other practitioner skills
  (such as pipeline troubleshooting, environment management) to understand API
  conventions if required.
apis:
  - cm
metadata:
  version: "0.1.0"
  lifecycle: experimental
---

# Cloud Manager API Reference

> **Tools available:** `api_request` for API calls, `read` / `glob` / `grep` for exploring docs.

## When to Use This Skill

**Use this skill when:**
- Looking up which Cloud Manager endpoint to use for a task
- Understanding request parameters, body schema, or response format for a CM endpoint
- Making direct CM API calls not covered by a specialized workflow skill
- Referencing CM API conventions while working within another practitioner skill

**Do NOT use for:**
- Conceptual "what is" or "how does it work" questions about AEM as a Cloud Service
- Tasks that already have a dedicated workflow skill (use that skill instead — it will reference this one as needed)

---

## API Reference Structure

```
cloud-manager-api/
├── SKILL.md
└── references/
    └── cm/                     # Cloud Manager APIs (service="cm")
        ├── _service.md         # Service overview, base path, endpoint index table
        └── <operation_id>.md   # Per-endpoint: method, path, params, body schema, usage example
```

Each **`_service.md`** contains: service description, base host, tags/categories, and a full endpoint index table with links to individual endpoint files.

Each **`<operation_id>.md`** contains: HTTP method and full path, query/path parameters with types, request body schema (for POST/PUT/PATCH), required non-standard headers, an `api_request` usage example, and response examples.

---

## Making API Calls

```
api_request(
    service="cm",                            # always "cm" for this reference
    path="api/programs",                     # path from gateway root, NO leading slash
    method="GET",                            # GET|POST|PUT|PATCH|DELETE
    body='{"...": "..."}',                   # JSON string, POST/PUT/PATCH only
    extra_headers='{"...": "..."}',          # only for non-standard headers
)
```

**Auto-injected headers** (never include these): `Authorization`, `x-api-key`, `x-gw-ims-org-id`, `x-sandbox-name`, `x-gw-ims-user-id`, `Content-Type`, `Accept`.

Use `extra_headers` only when an endpoint doc explicitly requires a header not in that list.

---

## Finding Endpoints

**1. Browse the service** — read `_service.md` for the endpoint index:
```
read("references/cm/_service.md")
```

**2. Search by keyword** across all endpoints:
```
grep("getExecution", "references/cm/*.md")
```

**3. List all endpoints** in the service:
```
glob("references/cm/*.md")
```

Each `_service.md` has: base host, tags, and a full endpoint table.
Each `<endpoint>.md` has: method, path, parameters, request body, `api_request()` example, response.

---

## Available Services — Cloud Manager (service="cm")

106 endpoints from the official [Cloud Manager API spec](https://raw.githubusercontent.com/AdobeDocs/cloudmanager-api-docs/main/swagger-specs/api.yaml), plus 2 hand-authored **undocumented** endpoints not present in that spec: [Create Pipeline](./references/cm/createpipeline.md) and [Get Pipeline Execution Failures](./references/cm/getexecutionfailures.md).

| Tag | Dir | Description |
|---|---|---|
| Programs | `cm/` | List, create, delete programs |
| Repositories | `cm/` | List program repositories and branches |
| Branches | `cm/` | Repository branch listing |
| Pipelines | `cm/` | List, get, create (undocumented), patch, delete pipelines; manage cache |
| Pipeline Execution | `cm/` | Start, list, inspect executions; advance/cancel steps; download step logs and artifacts; step metrics |
| Execution Artifacts | `cm/` | List and download artifacts produced by pipeline steps |
| Environments | `cm/` | Manage program environments and logs |
| Region Deployments | `cm/` | Region deployment management |
| Variables | `cm/` | Pipeline and environment variable management |
| Rapid Development Environments | `cm/` | RDE provisioning and lifecycle |
| Environment Restore From Backup | `cm/` | Backup-based environment restoration |
| IP Allowlist & Bindings | `cm/` | Manage IP allowlists and bind them to environments |
| Domain & Domain Mappings | `cm/` | Domain registration and CDN mappings |
| SSL Certificates | `cm/` | SSL certificate lifecycle |
| EDS Sites | `cm/` | Edge Delivery Services sites |
| Tenants / Regions / Network infrastructure | `cm/` | Advanced infrastructure resources |
| ContentSets / ContentFlows | `cm/` | Content transfer between environments |

> See [references/cm/_service.md](./references/cm/_service.md) for the complete endpoint table with direct links to each operation.

---

## Error Handling

| Status | Meaning | Action |
|---|---|---|
| 200-299 | Success | Parse `body` |
| 400 | Bad request / validation error | Inspect `body` for the specific message |
| 401 | Credentials missing or expired | Restart the session with valid IMS credentials |
| 403 | Permission denied | Check the technical account's product profile for Cloud Manager access |
| 404 | Program / pipeline / execution not found | Verify the IDs in the path |
| 429 | Rate limited | Back off and retry |
| 500+ | Server error | Retry once; if persistent, refer to Adobe Support |

---

## Handling Externalized (Spillover) Output

Large CM responses are automatically externalized by the platform. When a response
exceeds the tool output size limit, the inline result you receive is **only a preview
(the first ~2 KB)** followed by a marker:

```
<tool-externalized path="/workspace/.spillover/context_offload/<id>" original_bytes="<N>" />
```

The full response is written to the file at `path`. This happens most often on large
**unpaginated or high-cardinality lists** — `api/programs` on an org with many programs,
or big `environments` / `pipelines` / `repositories` / `contentFlows` lists.

**When you see this marker, the visible content is incomplete — never answer from the
preview.** Recover the full response from the file before responding:

- **Large JSON collections (recommended):** use `execute_code` to load and parse the file,
  then extract only the fields you need. For example:

  ```python
  import json
  with open("/workspace/.spillover/context_offload/<id>") as f:
      data = json.load(f)
  for p in data["body"]["_embedded"]["programs"]:
      print(p.get("id"), p.get("name"), p.get("status"))
  ```

- **Targeted lookup:** `grep` or `read` the `path` for a specific value.

Do **not** re-issue the same call hoping for a smaller result — the payload is genuinely
that large. Parse the spillover file instead. Note the platform preview marker only appears
when a result is externalized; smaller responses arrive inline in full as usual.

---

## Tips

- Paths in this reference do **not** include a leading slash. The gateway prepends the host (`https://cloudmanager.adobe.io`); pass paths exactly as documented.
- `programId` and `pipelineId` are numeric strings; `executionId`, `phaseId`, and `stepId` are likewise opaque strings — pass them verbatim, do not coerce types.
- Many list endpoints return paginated HAL+JSON responses. Look for `_embedded.<collection>` and `_links.next` fields.
- For pipeline executions, the failed step lives in `_embedded.stepStates[]` with `status` in `{FAILED, ERROR, CANCELLED}`.
