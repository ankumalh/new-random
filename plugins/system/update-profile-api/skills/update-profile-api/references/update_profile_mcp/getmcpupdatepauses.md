---
service: update_profile
tag: MCP Program
method: GET
path: mcp/programs/{cmProgramId}/updates/pauses
operation_id: getMCPUpdatePauses
---

# Get program update pauses



## Request

**Method:** `GET`
**Path:** `mcp/programs/{cmProgramId}/updates/pauses`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `cmProgramId` | path | integer (int64) | Yes | — | Cloud Manager Program ID |

## Usage

```
api_request(
    service="update_profile",
    path="mcp/programs/{cmProgramId}/updates/pauses",
    method="GET",
)
```

## Auth & Scope

`auth_mode: ims` (Authorization / x-api-key / x-gw-ims-org-id auto-injected). Requires scope `APPLICATION_READ`.

## Response

`application/hal+json`. Pauses are returned as an `_embedded` array of `UpdatePauseRepresentation` — each item has `id`, `reason`, `startDate`, `endDate`, and `status` (one of `ACTIVE`, `COMPLETED`, `EXTENDED`).
