---
service: cm
tag: Pipeline Execution
method: GET
path: api/program/{programId}/pipeline/{pipelineId}/execution/{executionId}/failures
operation_id: getExecutionFailures
---

# Get pipeline execution failures

Returns failures for a pipeline execution

## Request

**Method:** `GET`
**Path:** `api/program/{programId}/pipeline/{pipelineId}/execution/{executionId}/failures`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | string | Yes | — | Identifier of the program. |
| `pipelineId` | path | string | Yes | — | Identifier of the pipeline |
| `executionId` | path | string | Yes | — | Identifier of the execution |
| `start` | query | string | No | — | Pagination start parameter |
| `limit` | query | integer (int32) | No | — | Pagination limit parameter |
| `orderBy` | query | string | No | — | Sorting orderBy parameter. Query parameter not yet implemented |
| `property` | query | array[string] | No | — | Filtering property parameter. Query parameter not yet implemented |
| `type` | query | string | No | — | Filtering type parameter. Query parameter not yet implemented |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/pipeline/{pipelineId}/execution/{executionId}/failures",
    method="GET",
)
```

## Response

**Success:**
```json
{
  "executionId": 0,
  "executionStates": [],
  "_totalNumberOfItems": 0,
  "_page": {
    "start": 0,
    "limit": 0,
    "next": 0,
    "prev": 0,
    "orderBy": "string",
    "property": [],
    "type": "string"
  },
  "_links": {
    "next": {},
    "page": {},
    "prev": {},
    "self": {}
  }
}
```

**404:** No pipeline execution exists, or unknown pipeline or application
