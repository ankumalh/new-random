---
service: cm
tag: Pipelines
method: PATCH
path: api/program/{programId}/pipeline/{pipelineId}
operation_id: patchPipeline
---

# Patches Pipeline

Patches a pipeline within an program.

## Request

**Method:** `PATCH`
**Path:** `api/program/{programId}/pipeline/{pipelineId}`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | string | Yes | — | Identifier of the program |
| `pipelineId` | path | string | Yes | — | Identifier of the pipeline |

## Request Body

```json
{
  "phases": [
    {}
  ]
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `phases` | array | No | Pipeline phases to update |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/pipeline/{pipelineId}",
    method="PATCH",
    body={"phases": [{}]},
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
