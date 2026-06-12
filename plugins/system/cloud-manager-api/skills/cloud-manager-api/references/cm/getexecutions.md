---
service: cm
tag: Pipeline Execution
method: GET
path: api/program/{programId}/pipeline/{pipelineId}/executions
operation_id: getExecutions
---

# List Executions

Returns the history of pipeline executions in a newest to oldest order

## Request

**Method:** `GET`
**Path:** `api/program/{programId}/pipeline/{pipelineId}/executions`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | string | Yes | — | Identifier of the program. |
| `pipelineId` | path | string | Yes | — | Identifier of the pipeline |
| `start` | query | string | No | — | Pagination start parameter |
| `limit` | query | integer (int32) | No | — | Pagination limit parameter |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/pipeline/{pipelineId}/executions",
    method="GET",
)
```

## Response

**Success:**
```json
{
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
  "_embedded": {
    "executions": []
  },
  "_links": {
    "next": {},
    "page": {},
    "prev": {},
    "self": {}
  }
}
```
