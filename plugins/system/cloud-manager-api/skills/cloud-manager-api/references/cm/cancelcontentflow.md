---
service: cm
tag: ContentSets
method: DELETE
path: api/program/{programId}/contentFlow/{contentFlowId}
operation_id: cancelContentFlow
---

# Cancel content flow (Cloud Service only).

Cancel content flow

## Request

**Method:** `DELETE`
**Path:** `api/program/{programId}/contentFlow/{contentFlowId}`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | string | Yes | — | Identifier of the program |
| `contentFlowId` | path | string | Yes | — | Identifier of the content flow |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/contentFlow/{contentFlowId}",
    method="DELETE",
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
