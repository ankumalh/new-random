---
service: cm
tag: Execution Artifacts
method: GET
path: api/program/{programId}/pipeline/{pipelineId}/execution/{executionId}/phase/{phaseId}/step/{stepId}/artifact/{artifactId}
operation_id: getStepArtifact
---

# GetArtifact

Get artifact.

## Request

**Method:** `GET`
**Path:** `api/program/{programId}/pipeline/{pipelineId}/execution/{executionId}/phase/{phaseId}/step/{stepId}/artifact/{artifactId}`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | string | Yes | — | Identifier of the program. |
| `pipelineId` | path | string | Yes | — | Identifier of the pipeline |
| `executionId` | path | string | Yes | — | Identifier of the execution |
| `phaseId` | path | string | Yes | — | Identifier of the phase |
| `stepId` | path | string | Yes | — | Identifier of the step |
| `artifactId` | path | string | Yes | — | Identifier of the artifact |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/pipeline/{pipelineId}/execution/{executionId}/phase/{phaseId}/step/{stepId}/artifact/{artifactId}",
    method="GET",
)
```
