---
service: cm
tag: ContentSets
method: GET
path: api/program/{programId}/contentFlows
operation_id: listContentFlows
---

# List content flows for the program

List all content flows for a program

## Request

**Method:** `GET`
**Path:** `api/program/{programId}/contentFlows`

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
    path="api/program/{programId}/contentFlows",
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
    "contentFlows": []
  },
  "_links": {
    "next": {},
    "prev": {},
    "self": {}
  }
}
```
