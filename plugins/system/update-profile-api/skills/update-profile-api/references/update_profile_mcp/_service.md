---
service: update_profile_mcp
title: Update Profile - MCP API
version: 1.0.0
base_path: 
---

# Update Profile - MCP API

Internal MCP endpoints for managing program update preferences. Authenticates via IMS org ID header (no cmTenantId in path).

## Base Path

The gateway prepends the host from `UPDATE_PROFILE_URL` (dev `https://up-dev.adobe.io`, stg `https://up-stg.adobe.io`, prod `https://up.adobe.io`). Pass paths exactly as documented, with **no leading slash** (`path_prefix` is empty).

## Auth

`auth_mode: ims`. The runtime auto-injects `Authorization: Bearer <token>`, `x-api-key`, and `x-gw-ims-org-id`. Never set these headers manually in `api_request` calls.

Scopes:
- Reads (GET) require scope `APPLICATION_READ`.
- Mutations (PUT / POST / DELETE) require scope `UPDATE_PROFILE_MANAGE`.
- `GET mcp/code-freeze-periods` has no scope requirement.

## Usage

All endpoints in this service use `service="update_profile"`:

```
api_request(
    service="update_profile",
    path="mcp/programs/{cmProgramId}/status",
    method="GET",
)
```

## Response Format

Most endpoints return HAL+json (`application/hal+json`). Collection endpoints nest items under `_embedded` (e.g. alerts, pauses, update-free periods, code-freeze periods). The update-history endpoint is paged and nests its rows under `_embedded.updateHistoryList` with a `page` object (`size`, `totalElements`, `totalPages`, `number`).

## Tags

| Tag | Description |
|-----|-------------|
| MCP Program | Program info, alerts, update history, pauses, status |
| MCP Program Preferences | Quiet hours and update-free-period management |
| MCP Code Freeze Periods | Adobe-wide code freeze windows |

## Endpoints

| Method | Path | Summary |
|--------|------|---------|
| GET | `mcp/programs/{cmProgramId}` | [Get program](./getmcpprogrambyid.md) |
| GET | `mcp/programs/{cmProgramId}/alerts` | [Get alerts for a program](./getmcpprogramalerts.md) |
| GET | `mcp/programs/{cmProgramId}/updates/history` | [Get program update history](./getmcpupdatehistory.md) |
| GET | `mcp/programs/{cmProgramId}/updates/pauses` | [Get program update pauses](./getmcpupdatepauses.md) |
| GET | `mcp/programs/{cmProgramId}/status` | [Get program update status](./getmcpprogramstatus.md) |
| GET | `mcp/programs/{cmProgramId}/updates/preferences/quiet-hours` | [Get program quiet hours](./getmcpquiethours.md) |
| PUT | `mcp/programs/{cmProgramId}/updates/preferences/quiet-hours` | [Update program quiet hours](./updatemcpquiethours.md) |
| GET | `mcp/programs/{cmProgramId}/updates/preferences/update-free-periods` | [Get program update-free periods](./getmcpupdatefreeperiods.md) |
| POST | `mcp/programs/{cmProgramId}/updates/preferences/update-free-periods` | [Add program update-free period](./addmcpupdatefreeperiod.md) |
| GET | `mcp/programs/{cmProgramId}/updates/preferences/update-free-periods/{id}` | [Get a specific update-free period](./getmcpupdatefreeperiod.md) |
| DELETE | `mcp/programs/{cmProgramId}/updates/preferences/update-free-periods/{id}` | [Delete an update-free period](./deletemcpupdatefreeperiod.md) |
| GET | `mcp/code-freeze-periods` | [Get code freeze periods from past and next year](./getmcpcodefreezeperiods.md) |
