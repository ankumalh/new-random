---
service: cm
tag: ContentSets
method: GET
path: api/program/{programId}/contentSets
operation_id: getContentSets
---

# Lists Content Sets for program

Returns all content sets defined for the program.

## Request

**Method:** `GET`
**Path:** `api/program/{programId}/contentSets`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | string | Yes | — | Identifier of the program |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/contentSets",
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
    "contentSets": []
  },
  "_links": {
    "next": {},
    "page": {},
    "prev": {},
    "self": {}
  }
}
```
