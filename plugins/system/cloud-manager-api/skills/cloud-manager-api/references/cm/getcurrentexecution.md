---
service: cm
tag: Pipeline Execution
method: GET
path: api/program/{programId}/pipeline/{pipelineId}/execution
operation_id: getCurrentExecution
---

# Get current pipeline execution

Returns current pipeline execution if any.

## Request

**Method:** `GET`
**Path:** `api/program/{programId}/pipeline/{pipelineId}/execution`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | string | Yes | — | Identifier of the program. |
| `pipelineId` | path | string | Yes | — | Identifier of the pipeline |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/pipeline/{pipelineId}/execution",
    method="GET",
)
```

## Response

**Success:**
```json
{
  "id": "string",
  "programId": "14",
  "pipelineId": "10",
  "artifactsVersion": "string",
  "user": "0123456789ABCDE@AdobeID",
  "status": "string",
  "trigger": "string",
  "pipelineExecutionMode": "string",
  "createdAt": "string",
  "updatedAt": "string",
  "finishedAt": "string",
  "pipelineType": "CI_CD",
  "_embedded": {
    "stepStates": []
  },
  "_links": {
    "http://ns.adobe.com/adobecloud/rel/program": {},
    "http://ns.adobe.com/adobecloud/rel/pipeline": {},
    "self": {}
  }
}
```
