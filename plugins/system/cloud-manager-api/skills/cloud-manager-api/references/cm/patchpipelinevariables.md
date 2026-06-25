---
service: cm
tag: Variables
method: PATCH
path: api/program/{programId}/pipeline/{pipelineId}/variables
operation_id: patchPipelineVariables
---

# Patch User Pipeline Variables

Modify multiple pipeline variables. To delete a variable, include it with an empty value.

## Request

**Method:** `PATCH`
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
    method="PATCH",
    body=[{"name": "MY_VAR1", "value": "myValue", "type": "string"}],
)
```
