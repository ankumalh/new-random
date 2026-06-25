---
service: update_profile
tag: MCP Program Preferences
method: GET
path: mcp/programs/{cmProgramId}/updates/preferences/quiet-hours
operation_id: getMCPQuietHours
---

# Get program quiet hours



## Request

**Method:** `GET`
**Path:** `mcp/programs/{cmProgramId}/updates/preferences/quiet-hours`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `cmProgramId` | path | integer (int64) | Yes | — | Cloud Manager Program ID |

## Usage

```
api_request(
    service="update_profile",
    path="mcp/programs/{cmProgramId}/updates/preferences/quiet-hours",
    method="GET",
)
```

## Auth & Scope

`auth_mode: ims` (Authorization / x-api-key / x-gw-ims-org-id auto-injected). Requires scope `APPLICATION_READ`.

## Response

`application/hal+json` `QuietHoursRepresentation`:

```json
{
  "enabled": true,
  "startTime": "02:00:00+00:00",
  "duration": "PT6H",
  "_links": {}
}
```

`startTime` is a time-of-day with offset; `duration` is an ISO-8601 duration (e.g. `PT6H`).
