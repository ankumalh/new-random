---
service: cm
tag: ContentSets
method: PUT
path: api/program/{programId}/contentSet/{contentSetId}
operation_id: updateContentSet
---

# Update content set

Updates the content set

## Request

**Method:** `PUT`
**Path:** `api/program/{programId}/contentSet/{contentSetId}`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | string | Yes | — | Identifier of the program |
| `contentSetId` | path | string | Yes | — | Identifier of the content set |

## Request Body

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

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `id` | string | No | Identifier of the Content Set |
| `name` | string | No | The name of the content set |
| `paths` | array | No | Included asset paths |
| `programId` | string | No | Identifier of the program. Unique within the space. |
| `createdAt` | string | No | Create date |
| `updatedAt` | string | No | Update date |
| `_links` | object | No |  |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/contentSet/{contentSetId}",
    method="PUT",
    body={"id": "123", "name": "string", "paths": [{}]},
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
