---
service: update_profile
tag: MCP Program Preferences
method: PUT
path: mcp/programs/{cmProgramId}/updates/preferences/quiet-hours
operation_id: updateMCPQuietHours
---

# Update program quiet hours



## Request

**Method:** `PUT`
**Path:** `mcp/programs/{cmProgramId}/updates/preferences/quiet-hours`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `cmProgramId` | path | integer (int64) | Yes | — | Cloud Manager Program ID |

## Request Body

```json
{
  "enabled": true,
  "startTime": "02:00:00+00:00",
  "duration": "PT6H"
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `enabled` | boolean | No |  |
| `startTime` | string | No |  |
| `duration` | string | No |  |

## Usage

```
api_request(
    service="update_profile",
    path="mcp/programs/{cmProgramId}/updates/preferences/quiet-hours",
    method="PUT",
    body={"enabled": true, "startTime": "02:00:00+00:00", "duration": "PT6H"},
)
```

## Auth & Scope

`auth_mode: ims` (Authorization / x-api-key / x-gw-ims-org-id auto-injected). This is a mutation — requires scope `UPDATE_PROFILE_MANAGE`.

## Response

`application/hal+json` `QuietHoursRepresentation` reflecting the saved values (`enabled`, `startTime`, `duration`, `_links`). `startTime` is a time-of-day with offset (e.g. `02:00:00+00:00`); `duration` is an ISO-8601 duration (e.g. `PT6H`).
