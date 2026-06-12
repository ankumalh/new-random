---
service: cm
tag: Pipelines
method: DELETE
path: api/program/{programId}/pipeline/{pipelineId}/cache
operation_id: invalidateCache
---

# Invalidate Cache

Remove all cached artifacts and resets the cache to an empty state.

## Request

**Method:** `DELETE`
**Path:** `api/program/{programId}/pipeline/{pipelineId}/cache`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | string | Yes | — | Identifier of the program |
| `pipelineId` | path | string | Yes | — | Identifier of the pipeline |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/pipeline/{pipelineId}/cache",
    method="DELETE",
)
```
