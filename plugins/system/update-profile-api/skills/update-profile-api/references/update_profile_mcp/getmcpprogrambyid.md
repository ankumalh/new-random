---
service: update_profile
tag: MCP Program
method: GET
path: mcp/programs/{cmProgramId}
operation_id: getMCPProgramById
---

# Get program

Retrieves program information by program ID

## Request

**Method:** `GET`
**Path:** `mcp/programs/{cmProgramId}`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `cmProgramId` | path | integer (int64) | Yes | — | Cloud Manager Program ID |

## Usage

```
api_request(
    service="update_profile",
    path="mcp/programs/{cmProgramId}",
    method="GET",
)
```

## Auth & Scope

`auth_mode: ims` (Authorization / x-api-key / x-gw-ims-org-id auto-injected). Requires scope `APPLICATION_READ`.

## Response

`application/hal+json` `ProgramRepresentation` — `cmProgramId`, `name`, `roEnabled`, `updateLowerEnvsEarly`, `skipEnvironments[]`, embedded `quietHours`, `scheduleEnabled`, `updateFreePeriods[]`, timestamps, and `_links`. `404` if the program is not found.
