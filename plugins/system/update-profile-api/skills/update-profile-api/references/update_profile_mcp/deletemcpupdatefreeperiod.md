---
service: update_profile
tag: MCP Program Preferences
method: DELETE
path: mcp/programs/{cmProgramId}/updates/preferences/update-free-periods/{id}
operation_id: deleteMCPUpdateFreePeriod
---

# Delete an update-free period



## Request

**Method:** `DELETE`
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
    method="DELETE",
)
```

## Auth & Scope

`auth_mode: ims` (Authorization / x-api-key / x-gw-ims-org-id auto-injected). This is a mutation — requires scope `UPDATE_PROFILE_MANAGE`.

## Response

`200 application/hal+json` — returns the updated `_embedded` array of `UpdateFreePeriodRepresentation` (the remaining periods after removal).

**Important:** `409 Conflict` is returned if the period has already started or finished — only periods that have not yet started can be deleted. The `409` body is an `ErrorResponse` (`status`, `title`, `detail`); surface its `detail` to the user rather than retrying.
