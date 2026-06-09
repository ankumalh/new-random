---
name: update-profile-api
description: "Update Profile MCP API reference and gateway. Provides endpoint documentation for AEM Cloud Manager program update preferences — quiet hours, update-free periods, update history, update pauses, program status, program alerts, and Adobe-wide code-freeze periods (12 endpoints) — for use with the api_request tool. Use this skill to look up Update Profile endpoints, understand request and response schemas, or make Update Profile API calls. You can refer to this skill from other practitioner skills (such as release management, quiet-hours, or update-free-period workflows) to understand API conventions if required."
apis:
  - update_profile
metadata:
  version: "0.1.0"
  lifecycle: experimental
---

# Update Profile API Reference

> **Tools available:** `api_request` for API calls, `read` / `glob` / `grep` for exploring docs.

## When to Use This Skill

**Use this skill when:**
- Looking up which Update Profile endpoint to use for a task
- Understanding request parameters, body schema, or response format for an Update Profile endpoint
- Making direct Update Profile API calls not covered by a specialized workflow skill
- Referencing Update Profile API conventions while working within another practitioner skill

**Do NOT use for:**
- Conceptual "what is" or "how does it work" questions about AEM update management
- Tasks that already have a dedicated workflow skill (use that skill instead — it will reference this one as needed)

---

## API Reference Structure

```
update-profile-api/
├── SKILL.md
└── references/
    └── update_profile_mcp/        # Update Profile MCP APIs (service="update_profile")
        ├── _service.md            # Service overview, auth, endpoint index table
        └── <operation_id>.md      # Per-endpoint: method, path, params, body, auth/scope, response
```

Each **`_service.md`** contains: service description, auth and scope summary, response-format notes, and a full endpoint index table with links to individual endpoint files.

Each **`<operation_id>.md`** contains: HTTP method and full path, query/path parameters with types, request body schema (for POST/PUT), required scope, an `api_request` usage example, and response notes.

---

## Making API Calls

```
api_request(
    service="update_profile",                # always "update_profile" for this reference
    path="mcp/programs/{id}/status",          # path from gateway root, NO leading slash
    method="GET",                             # GET|PUT|POST|DELETE
    body='{"...": "..."}',                    # JSON string, PUT/POST only
)
```

**Auth mode:** `ims`. The runtime auto-injects `Authorization: Bearer <token>`, `x-api-key`, and `x-gw-ims-org-id`. **Never** include these headers manually in `api_request` calls. There is no `path_prefix`; paths are passed exactly as documented with no leading slash.

**Scopes:** reads (GET) require `APPLICATION_READ`; mutations (PUT / POST / DELETE) require `UPDATE_PROFILE_MANAGE`. `GET mcp/code-freeze-periods` requires authentication only (no specific scope).

---

## Finding Endpoints

**1. Browse the service** — read `_service.md` for the endpoint index:
```
read("references/update_profile_mcp/_service.md")
```

**2. Search by keyword** across all endpoints:
```
grep("quiet-hours", "references/update_profile_mcp/*.md")
```

**3. List all endpoints** in the service:
```
glob("references/update_profile_mcp/*.md")
```

Each `_service.md` has: auth/scope summary, response-format notes, and a full endpoint table.
Each `<endpoint>.md` has: method, path, parameters, request body, scope, `api_request()` example, response.

---

## Available Services — Update Profile (service="update_profile")

12 endpoints from the Update Profile - MCP API spec (`https://up.adobe.io`, base URL env `UPDATE_PROFILE_URL`).

| Tag | Dir | Description |
|---|---|---|
| MCP Program | `update_profile_mcp/` | Get program, alerts, update history (paged), update pauses, update status |
| MCP Program Preferences | `update_profile_mcp/` | Get/set quiet hours; list/get/add/delete update-free periods |
| MCP Code Freeze Periods | `update_profile_mcp/` | List Adobe-wide code-freeze windows (past and next year) |

> See [references/update_profile_mcp/_service.md](./references/update_profile_mcp/_service.md) for the complete endpoint table with direct links to each operation.

---

## Response Format Notes

- Most endpoints return HAL+json (`application/hal+json`). Collection endpoints (alerts, pauses, update-free periods, code-freeze periods) nest their items under an `_embedded` array.
- The update-history endpoint is paged: rows are nested under `_embedded.updateHistoryList[]` (not a plain `_embedded` array), with paging metadata in a `page` object (`size`, `totalElements`, `totalPages`, `number`) and a `_links.next` for the next page.
- `DELETE` on an update-free period returns `409 Conflict` if the period has already started or finished — only not-yet-started periods can be deleted. Surface the `detail` from the `ErrorResponse` body rather than retrying.

---

## Error Handling

| Status | Meaning | Action |
|---|---|---|
| 200-299 | Success | Parse `body` |
| 401 | Credentials missing or expired | Restart the session with valid IMS credentials |
| 403 | Permission denied / missing scope | Confirm the technical account has the required scope (`APPLICATION_READ` for reads, `UPDATE_PROFILE_MANAGE` for mutations) |
| 404 | Program / resource not found | Verify `cmProgramId` (and `id` for a specific period) in the path |
| 409 | Cannot delete a started/finished update-free period | Surface the `ErrorResponse.detail`; do not retry |
| 500+ | Server error | Retry once; if persistent, refer to Adobe Support |

---

## Tips

- Paths in this reference do **not** include a leading slash. The gateway prepends the host from `UPDATE_PROFILE_URL` (dev `https://up-dev.adobe.io`, stg `https://up-stg.adobe.io`, prod `https://up.adobe.io`); pass paths exactly as documented.
- `cmProgramId` is a numeric (int64) Cloud Manager program ID; update-free-period `id` is a UUID string — pass each verbatim, do not coerce types.
- Quiet hours use `startTime` as a time-of-day with offset (e.g. `02:00:00+00:00`) and `duration` as an ISO-8601 duration (e.g. `PT6H`).
- When adding an update-free period, do NOT send the read-only `id`, `createdAt`, or `updatedAt` fields — the server assigns them.
