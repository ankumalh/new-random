---
service: cm
tag: ContentSets
method: GET
path: api/program/{programId}/contentSet/{contentSetId}
operation_id: getContentSet
---

# Get content set

Gets a content set by Id

## Request

**Method:** `GET`
**Path:** `api/program/{programId}/contentSet/{contentSetId}`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | string | Yes | — | Identifier of the program |
| `contentSetId` | path | string | Yes | — | Identifier of the content set |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/contentSet/{contentSetId}",
    method="GET",
)
```

## Response

**Success:**
```json
{
  "id": "123",
  "name": "string",
  "paths": [
    {}
  ],
  "programId": "658",
  "createdAt": "string",
  "updatedAt": "string",
  "_links": {
    "http://ns.adobe.com/adobecloud/rel/program": {},
    "self": {}
  }
}
```
