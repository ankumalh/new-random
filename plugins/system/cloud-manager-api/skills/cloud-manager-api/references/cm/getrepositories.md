---
service: cm
tag: Repositories
method: GET
path: api/program/{programId}/repositories
operation_id: getRepositories
---

# Lists Repositories

Lists all Repositories in an program

## Request

**Method:** `GET`
**Path:** `api/program/{programId}/repositories`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | string | Yes | — | Identifier of the program |
| `start` | query | string | No | 0 | Pagination start parameter |
| `limit` | query | integer (int32) | No | 20 | Pagination limit parameter |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/repositories",
    method="GET",
)
```

## Response

**Success:**
```json
{
  "_totalNumberOfItems": 0,
  "_page": {
    "start": 0,
    "limit": 0,
    "next": 0,
    "prev": 0,
    "orderBy": "string",
    "property": [],
    "type": "string"
  },
  "_embedded": {
    "repositories": []
  },
  "_links": {
    "next": {},
    "page": {},
    "prev": {},
    "self": {}
  }
}
```
