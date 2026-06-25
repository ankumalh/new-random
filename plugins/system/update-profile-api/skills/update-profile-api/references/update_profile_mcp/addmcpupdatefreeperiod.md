---
service: update_profile
tag: MCP Program Preferences
method: POST
path: mcp/programs/{cmProgramId}/updates/preferences/update-free-periods
operation_id: addMCPUpdateFreePeriod
---

# Add program update-free period



## Request

**Method:** `POST`
**Path:** `mcp/programs/{cmProgramId}/updates/preferences/update-free-periods`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `cmProgramId` | path | integer (int64) | Yes | — | Cloud Manager Program ID |

## Request Body

`UpdateFreePeriodDto`. `id`, `createdAt`, and `updatedAt` are read-only — do NOT send them; the server assigns them.

```json
{
  "startDate": "2026-07-01T00:00:00Z",
  "endDate": "2026-07-08T00:00:00Z",
  "higherEnvsOnly": false
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `startDate` | string (date-time) | Yes | Start of the update-free window |
| `endDate` | string (date-time) | No | End of the update-free window |
| `higherEnvsOnly` | boolean | No | Default `false`; when true, applies only to higher environments |

## Usage

```
api_request(
    service="update_profile",
    path="mcp/programs/{cmProgramId}/updates/preferences/update-free-periods",
    method="POST",
    body={"startDate": "2026-07-01T00:00:00Z", "endDate": "2026-07-08T00:00:00Z", "higherEnvsOnly": false},
)
```

## Auth & Scope

`auth_mode: ims` (Authorization / x-api-key / x-gw-ims-org-id auto-injected). This is a mutation — requires scope `UPDATE_PROFILE_MANAGE`.

## Response

`application/hal+json`. Returns the updated `_embedded` array of `UpdateFreePeriodRepresentation` (the full list including the newly added period).
