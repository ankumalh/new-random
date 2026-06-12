---
service: cm
tag: ContentSets
method: POST
path: api/program/{programId}/contentSets
operation_id: createContentSet
---

# Create content set

create a content set

## Request

**Method:** `POST`
**Path:** `api/program/{programId}/contentSets`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | string | Yes | — | Identifier of the program |

## Request Body

```json
{
  "name": "string",
  "description": "string",
  "paths": [
    {}
  ]
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `name` | string | No | The name of this content set. |
| `description` | string | No | The description of this content set. |
| `paths` | array | No | Included asset paths |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/contentSets",
    method="POST",
    body={"name": "string", "description": "string", "paths": [{}]},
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
