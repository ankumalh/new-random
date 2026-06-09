---
service: cm
tag: EDS Sites
method: DELETE
path: api/program/{programId}/site/{siteId}
operation_id: deleteSite
---

# Delete Site



## Request

**Method:** `DELETE`
**Path:** `api/program/{programId}/site/{siteId}`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | string | Yes | — |  |
| `siteId` | path | integer (int64) | Yes | — |  |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/site/{siteId}",
    method="DELETE",
)
```

## Response

**Success:**
```json
{
  "siteId": 0,
  "programId": "string",
  "siteName": "string",
  "repoUrl": "string",
  "siteStatus": "string",
  "validationToken": "string",
  "createdAt": 0,
  "modifiedAt": 0,
  "deletedAt": 0,
  "deleted": true,
  "_links": {
    "self": {},
    "sites": {}
  }
}
```
