---
service: cm
tag: Pipeline Execution
method: GET
path: api/program/{programId}/pipeline/{pipelineId}/execution/{executionId}/phase/{phaseId}/step/{stepId}
operation_id: stepState
---

# Get step state



## Request

**Method:** `GET`
**Path:** `api/program/{programId}/pipeline/{pipelineId}/execution/{executionId}/phase/{phaseId}/step/{stepId}`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | string | Yes | — | Identifier of the program. |
| `pipelineId` | path | string | Yes | — | Identifier of the pipeline |
| `executionId` | path | string | Yes | — | Identifier of the execution |
| `phaseId` | path | string | Yes | — | Identifier of the phase |
| `stepId` | path | string | Yes | — | Identifier of the step |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/pipeline/{pipelineId}/execution/{executionId}/phase/{phaseId}/step/{stepId}",
    method="GET",
)
```

## Response

**Success:**
```json
{
  "id": "string",
  "stepId": "string",
  "phaseId": "string",
  "action": "build",
  "repository": "string",
  "branch": "string",
  "environment": "string",
  "environmentId": "string",
  "environmentType": "string",
  "startedAt": "string",
  "finishedAt": "string",
  "commitId": "string",
  "details": {
    "deployCommands": "string",
    "currentDeployCommandId": "string",
    "environmentUrls": [],
    "deploymentStepDescription": "string",
    "input": {}
  },
  "status": "NOT_STARTED",
  "_links": {
    "http://ns.adobe.com/adobecloud/rel/execution": {},
    "http://ns.adobe.com/adobecloud/rel/pipeline": {},
    "http://ns.adobe.com/adobecloud/rel/pipeline/logs": {},
    "http://ns.adobe.com/adobecloud/rel/pipeline/metrics": {},
    "http://ns.adobe.com/adobecloud/rel/pipeline/reExecute": {},
    "http://ns.adobe.com/adobecloud/rel/pipeline/advance": {},
    "http://ns.adobe.com/adobecloud/rel/pipeline/cancel": {},
    "http://ns.adobe.com/adobecloud/rel/program": {},
    "self": {}
  }
}
```
