---
service: cm
tag: Pipelines
method: GET
path: api/program/{programId}/pipeline/{pipelineId}
operation_id: getPipeline
---

# Get Pipeline

Returns a pipeline by its id

## Request

**Method:** `GET`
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
    method="GET",
)
```

## Response

**Success:**
```json
{
  "id": "29",
  "programId": "14",
  "name": "AcmeCorp Main Pipeline",
  "trigger": "MANUAL",
  "status": "IDLE",
  "createdAt": "string",
  "updatedAt": "string",
  "lastStartedAt": "string",
  "lastFinishedAt": "string",
  "phases": [
    {}
  ],
  "type": "CI_CD",
  "_links": {
    "http://ns.adobe.com/adobecloud/rel/program": {},
    "http://ns.adobe.com/adobecloud/rel/execution": {},
    "http://ns.adobe.com/adobecloud/rel/execution/id": {},
    "http://ns.adobe.com/adobecloud/rel/executions": {},
    "http://ns.adobe.com/adobecloud/rel/variables": {},
    "http://ns.adobe.com/adobecloud/rel/rollbackLastSuccessfulExecution": {},
    "http://ns.adobe.com/adobecloud/rel/cache": {},
    "self": {}
  }
}
```
