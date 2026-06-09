---
service: update_profile
tag: MCP Program
method: GET
path: mcp/programs/{cmProgramId}/status
operation_id: getMCPProgramStatus
---

# Get program update status



## Request

**Method:** `GET`
**Path:** `mcp/programs/{cmProgramId}/status`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `cmProgramId` | path | integer (int64) | Yes | — | Cloud Manager Program ID |

## Usage

```
api_request(
    service="update_profile",
    path="mcp/programs/{cmProgramId}/status",
    method="GET",
)
```

## Auth & Scope

`auth_mode: ims` (Authorization / x-api-key / x-gw-ims-org-id auto-injected). Requires scope `APPLICATION_READ`.

## Response

`application/json` `ProgramUpdateStatus`. `404` if the program is not found.

**Success:**
```json
{
  "status": "UPDATES_ENABLED | UPDATES_DISABLED",
  "devUpdatesStatus": "DEV_UPDATES_ENABLED | DEV_UPDATES_DISABLED",
  "manualDevUpdatesStatus": "MANUAL_DEV_UPDATES_ENABLED | MANUAL_DEV_UPDATES_DISABLED"
}
```
