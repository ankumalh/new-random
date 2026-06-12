---
service: cm
tag: Pipeline Execution
method: GET
path: api/program/{programId}/pipeline/{pipelineId}/execution/{executionId}/phase/{phaseId}/step/{stepId}/metrics
operation_id: stepMetric
---

# Get step metrics



## Request

**Method:** `GET`
**Path:** `api/program/{programId}/pipeline/{pipelineId}/execution/{executionId}/phase/{phaseId}/step/{stepId}/metrics`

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
    path="api/program/{programId}/pipeline/{pipelineId}/execution/{executionId}/phase/{phaseId}/step/{stepId}/metrics",
    method="GET",
)
```

## Response

**Success:**
```json
{
  "metrics": [
    {}
  ]
}
```
