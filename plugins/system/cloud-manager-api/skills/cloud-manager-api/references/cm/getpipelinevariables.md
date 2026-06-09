---
service: cm
tag: Variables
method: GET
path: api/program/{programId}/pipeline/{pipelineId}/variables
operation_id: getPipelineVariables
---

# List User Pipeline Variables

List the user defined variables for an pipeline.

## Request

**Method:** `GET`
**Path:** `api/program/{programId}/pipeline/{pipelineId}/variables`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | string | Yes | — | Identifier of the program |
| `pipelineId` | path | string | Yes | — | Identifier of the pipeline |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/pipeline/{pipelineId}/variables",
    method="GET",
)
```

## Response

**Success:**
```json
{
  "_totalNumberOfItems": 1,
  "_embedded": {
    "variables": "[{ 'name':'variable1Name', 'value':'variable1Value'}, { 'name':'variable1Name', 'value':'variable1Value', 'service':'author'}, { 'name':'variable2Name', 'type':'secretString', 'value':'variable2SecretValue'}]"
  },
  "_links": {
    "http://ns.adobe.com/adobecloud/rel/environment": {},
    "http://ns.adobe.com/adobecloud/rel/pipeline": {},
    "http://ns.adobe.com/adobecloud/rel/program": {},
    "self": {}
  }
}
```
