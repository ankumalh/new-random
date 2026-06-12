---
service: cm
tag: Pipeline Execution
method: PUT
path: api/program/{programId}/pipeline/{pipelineId}/execution/{executionId}/phase/{phaseId}/step/{stepId}/cancel
operation_id: cancelPipelineExecutionStep
---

# Cancel

Post to this url in order to cancel the current pipeline execution. Link is present in output only in that case.

## Request

**Method:** `PUT`
**Path:** `api/program/{programId}/pipeline/{pipelineId}/execution/{executionId}/phase/{phaseId}/step/{stepId}/cancel`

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
    path="api/program/{programId}/pipeline/{pipelineId}/execution/{executionId}/phase/{phaseId}/step/{stepId}/cancel",
    method="PUT",
    body={},
)
```
