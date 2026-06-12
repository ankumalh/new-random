---
service: cm
tag: Pipelines
method: GET
path: api/program/{programId}/pipelines
operation_id: getPipelines
---

# List Pipelines

Returns all the pipelines that the requesting user has access to in an program

## Request

**Method:** `GET`
**Path:** `api/program/{programId}/pipelines`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | string | Yes | — | Identifier of the program |
| `type` | query | string | No | — | Type of the pipelines |
| `start` | query | string | No | 0 | Pagination start parameter |
| `limit` | query | integer (int32) | No | 500 | Pagination limit parameter |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/pipelines",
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
    "pipelines": []
  },
  "_links": {
    "next": {},
    "page": {},
    "prev": {},
    "self": {}
  }
}
```
