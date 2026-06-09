---
service: cm
tag: ContentSets
method: DELETE
path: api/program/{programId}/contentSet/{contentSetId}
operation_id: deleteContentSet
---

# Delete content set

Deletes the content set by Id

## Request

**Method:** `DELETE`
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
    method="DELETE",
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
