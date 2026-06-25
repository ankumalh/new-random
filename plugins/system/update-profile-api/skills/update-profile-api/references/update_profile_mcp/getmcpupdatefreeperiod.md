---
service: update_profile
tag: MCP Program Preferences
method: GET
path: mcp/programs/{cmProgramId}/updates/preferences/update-free-periods/{id}
operation_id: getMCPUpdateFreePeriod
---

# Get a specific update-free period



## Request

**Method:** `GET`
**Path:** `mcp/programs/{cmProgramId}/updates/preferences/update-free-periods/{id}`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `cmProgramId` | path | integer (int64) | Yes | — | Cloud Manager Program ID |
| `id` | path | string (uuid) | Yes | — |  |

## Usage

```
api_request(
    service="update_profile",
    path="mcp/programs/{cmProgramId}/updates/preferences/update-free-periods/{id}",
    method="GET",
)
```

## Auth & Scope

`auth_mode: ims` (Authorization / x-api-key / x-gw-ims-org-id auto-injected). Requires scope `APPLICATION_READ`.

## Response

`application/hal+json` single `UpdateFreePeriodRepresentation` — `id`, `startDate`, `endDate`, `higherEnvsOnly`, `createdAt`, `updatedAt`, `_links`. `{id}` is the UUID of the period (from the list endpoint).
