---
service: update_profile
tag: MCP Code Freeze Periods
method: GET
path: mcp/code-freeze-periods
operation_id: getMCPCodeFreezePeriods
---

# Get code freeze periods from past and next year



## Request

**Method:** `GET`
**Path:** `mcp/code-freeze-periods`

## Usage

```
api_request(
    service="update_profile",
    path="mcp/code-freeze-periods",
    method="GET",
)
```

## Auth & Scope

`auth_mode: ims` (Authorization / x-api-key / x-gw-ims-org-id auto-injected). No specific scope is required for this endpoint (authentication only). Not program-scoped — returns Adobe-wide code freeze windows.

## Response

`application/hal+json`. Returns an `_embedded` array of `CodeFreezePeriodRepresentation` covering the past and next year — each item has `id`, `name`, `referenceId`, `startDate`, `endDate`, `deleted`, `deletedAt` (nullable), `createdAt`, `updatedAt`, `_links`.
