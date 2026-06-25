---
service: cm
tag: Pipelines
method: DELETE
path: api/program/{programId}/pipeline/{pipelineId}
operation_id: deletePipeline
---

# Delete a Pipeline

Delete a pipeline. All the data is wiped.

## Request

**Method:** `DELETE`
**Path:** `api/program/{programId}/pipeline/{pipelineId}`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | string | Yes | — | Identifier of the program |
| `pipelineId` | path | string | Yes | — | Identifier of the pipeline |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/pipeline/{pipelineId}",
    method="DELETE",
)
```
