---
service: cm
tag: ContentSets
method: GET
path: api/program/{programId}/contentFlow/{contentFlowId}/logs
operation_id: getContentFlowLogs
---

# Get Content Flow Logs

Get Content Flow Logs

## Request

**Method:** `GET`
**Path:** `api/program/{programId}/contentFlow/{contentFlowId}/logs`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | string | Yes | — | Identifier of the program |
| `contentFlowId` | path | string | Yes | — | Identifier of the content flow |
| `jobType` | query | string | Yes | — | Job type (import, export) |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/contentFlow/{contentFlowId}/logs",
    method="GET",
)
```

## Response

**Success:**
```json
{
  "download": {
    "redirect": "string"
  },
  "logs/tail": {
    "redirect": "string"
  }
}
```
