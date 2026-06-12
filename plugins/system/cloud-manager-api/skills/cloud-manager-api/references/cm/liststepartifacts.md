---
service: cm
tag: Execution Artifacts
method: GET
path: api/program/{programId}/pipeline/{pipelineId}/execution/{executionId}/phase/{phaseId}/step/{stepId}/artifacts
operation_id: listStepArtifacts
---

# ListArtifacts

Get the list of artifacts associated with a step.

## Request

**Method:** `GET`
**Path:** `api/program/{programId}/pipeline/{pipelineId}/execution/{executionId}/phase/{phaseId}/step/{stepId}/artifacts`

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
    path="api/program/{programId}/pipeline/{pipelineId}/execution/{executionId}/phase/{phaseId}/step/{stepId}/artifacts",
    method="GET",
)
```

## Response

**Success:**
```json
{
  "_totalNumberOfItems": 0,
  "_embedded": {
    "artifacts": []
  },
  "_links": {
    "next": {},
    "prev": {},
    "self": {}
  }
}
```
