---
service: update_profile
tag: MCP Program Preferences
method: GET
path: mcp/programs/{cmProgramId}/updates/preferences/update-free-periods
operation_id: getMCPUpdateFreePeriods
---

# Get program update-free periods



## Request

**Method:** `GET`
**Path:** `mcp/programs/{cmProgramId}/updates/preferences/update-free-periods`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `cmProgramId` | path | integer (int64) | Yes | — | Cloud Manager Program ID |

## Usage

```
api_request(
    service="update_profile",
    path="mcp/programs/{cmProgramId}/updates/preferences/update-free-periods",
    method="GET",
)
```

## Auth & Scope

`auth_mode: ims` (Authorization / x-api-key / x-gw-ims-org-id auto-injected). Requires scope `APPLICATION_READ`.

## Response

`application/hal+json`. Periods are returned as an `_embedded` array of `UpdateFreePeriodRepresentation` — each item has `id`, `startDate`, `endDate`, `higherEnvsOnly`, `createdAt`, `updatedAt`, and `_links`.
