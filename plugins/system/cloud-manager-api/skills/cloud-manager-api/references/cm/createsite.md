---
service: cm
tag: EDS Sites
method: POST
path: api/program/{programId}/sites
operation_id: createSite
---

# Create Site



## Request

**Method:** `POST`
**Path:** `api/program/{programId}/sites`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | string | Yes | — |  |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/sites",
    method="POST",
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
