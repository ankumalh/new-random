---
service: cm
tag: ContentSets
method: POST
path: api/program/{programId}/environment/{environmentId}/contentFlow
operation_id: createContentFlow
---

# Execute content flow using content set

Executes a content flow

## Request

**Method:** `POST`
**Path:** `api/program/{programId}/environment/{environmentId}/contentFlow`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | string | Yes | — | Identifier of the program |
| `environmentId` | path | string | Yes | — | Identifier of the source environment |

## Request Body

```json
{
  "contentSetId": "string",
  "destEnvironmentId": "string",
  "tier": "author",
  "includeACL": true,
  "destProgramId": "string",
  "mergeExcludePaths": true,
  "copyVersions": true
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `contentSetId` | string | No |  |
| `destEnvironmentId` | string | No |  |
| `tier` | string | No | tier |
| `includeACL` | boolean | No | includeACL |
| `destProgramId` | string | No | destProgramId |
| `mergeExcludePaths` | boolean | No | mergeExcludePaths |
| `copyVersions` | boolean | No | copyVersions |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/environment/{environmentId}/contentFlow",
    method="POST",
    body={"contentSetId": "string", "destEnvironmentId": "string", "tier": "author"},
)
```

## Response

**Success:**
```json
{
  "contentSetId": "string",
  "contentSetName": "string",
  "srcEnvironmentId": "string",
  "srcEnvironmentName": "string",
  "destEnvironmentId": "string",
  "destEnvironmentName": "string",
  "tier": "string",
  "status": "string",
  "destProgramId": "string",
  "resultDetails": {
    "exportResult": {},
    "importResult": {},
    "transferProgress": "string"
  },
  "_links": {
    "http://ns.adobe.com/adobecloud/rel/contentSet": {},
    "http://ns.adobe.com/adobecloud/rel/program": {},
    "http://ns.adobe.com/adobecloud/rel/environment": {},
    "http://ns.adobe.com/adobecloud/rel/destEnvironment": {},
    "self": {}
  }
}
```
