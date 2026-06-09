---
service: cm
tag: EDS Sites
method: PUT
path: api/program/{programId}/site/{siteId}/validate
operation_id: validateSite
---

# Validate Site



## Request

**Method:** `PUT`
**Path:** `api/program/{programId}/site/{siteId}/validate`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | string | Yes | — | Identifier of the program |
| `siteId` | path | integer (int64) | Yes | — | Identifier of the site |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/site/{siteId}/validate",
    method="PUT",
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
