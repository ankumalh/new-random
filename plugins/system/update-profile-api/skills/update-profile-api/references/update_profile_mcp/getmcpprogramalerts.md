---
service: update_profile
tag: MCP Program
method: GET
path: mcp/programs/{cmProgramId}/alerts
operation_id: getMCPProgramAlerts
---

# Get alerts for a program



## Request

**Method:** `GET`
**Path:** `mcp/programs/{cmProgramId}/alerts`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `cmProgramId` | path | integer (int64) | Yes | — | Cloud Manager Program ID |

## Usage

```
api_request(
    service="update_profile",
    path="mcp/programs/{cmProgramId}/alerts",
    method="GET",
)
```

## Auth & Scope

`auth_mode: ims` (Authorization / x-api-key / x-gw-ims-org-id auto-injected). Requires scope `APPLICATION_READ`.

## Response

`application/hal+json`. Alerts are returned as an `_embedded` array of `ProgramAlertRepresentation` — each item has `alertType` (one of `UPDATE_PAUSE_ACTIVE`, `UPDATE_PAUSE_ENDED`, `UPDATE_FREE_PERIOD_STARTING`, `UPDATE_FREE_PERIOD_ENDED`, `UPDATE_FREE_PERIOD_ACTIVE`) and `eventTime`.
