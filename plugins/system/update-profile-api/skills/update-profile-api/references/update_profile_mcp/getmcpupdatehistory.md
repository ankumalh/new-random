---
service: update_profile
tag: MCP Program
method: GET
path: mcp/programs/{cmProgramId}/updates/history
operation_id: getMCPUpdateHistory
---

# Get program update history



## Request

**Method:** `GET`
**Path:** `mcp/programs/{cmProgramId}/updates/history`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `cmProgramId` | path | integer (int64) | Yes | — | Cloud Manager Program ID |
| `page` | query | integer | No | 0 |  |
| `size` | query | integer | No | 20 |  |
| `sort` | query | string | No | — |  |

## Usage

```
api_request(
    service="update_profile",
    path="mcp/programs/{cmProgramId}/updates/history",
    method="GET",
)
```

With paging:

```
api_request(
    service="update_profile",
    path="mcp/programs/{cmProgramId}/updates/history?page=0&size=20&sort=createdAt,desc",
    method="GET",
)
```

## Auth & Scope

`auth_mode: ims` (Authorization / x-api-key / x-gw-ims-org-id auto-injected). Requires scope `APPLICATION_READ`.

## Response

`application/hal+json` `PagedUpdateHistory`. Rows are nested under `_embedded.updateHistoryList[]` (NOT a plain `_embedded` array). Each `UpdateHistoryRepresentation` has `id`, `referenceId`, `createdAt`, `releaseId`, `previousReleaseId`, `cmEnvironmentId`, `currentAemVersion`, `previousAemVersion`. Paging metadata is in the `page` object (`size`, `totalElements`, `totalPages`, `number`). Follow `_links.next` for the next page.

```json
{
  "_embedded": {
    "updateHistoryList": [
      {
        "id": "uuid",
        "referenceId": 0,
        "createdAt": "2026-01-01T00:00:00Z",
        "releaseId": 0,
        "previousReleaseId": 0,
        "cmEnvironmentId": 0,
        "currentAemVersion": "string",
        "previousAemVersion": "string"
      }
    ]
  },
  "page": { "size": 20, "totalElements": 0, "totalPages": 0, "number": 0 }
}
```
