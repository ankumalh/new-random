---
service: cm
tag: Pipeline Execution
method: PUT
path: api/program/{programId}/pipeline/{pipelineId}/execution
operation_id: startPipeline
---

# Start the pipeline

Starts the Pipeline. This works only if the pipeline is not already started.

## Request

**Method:** `PUT`
**Path:** `api/program/{programId}/pipeline/{pipelineId}/execution`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | string | Yes | — | Identifier of the program. |
| `pipelineId` | path | string | Yes | — | Identifier of the pipeline |
| `pipelineExecutionMode` | query | string | No | NORMAL | The mode in which to run the execution. EMERGENCY mode will skip certain steps and is only available to select AMS customers. Values: `NORMAL`, `EMERGENCY`. |
| `stepId` | query | string | No | — | Identifier of the step from which the re-execution will start |
| `sourceExecutionId` | query | string | No | — | Identifier of the source execution from which the execution will start |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/pipeline/{pipelineId}/execution",
    method="PUT",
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
