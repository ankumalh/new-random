---
service: cm
tag: ContentSets
method: GET
path: api/program/{programId}/contentFlow/{contentFlowId}/logs/download
operation_id: downloadLogs
---

# Download content flow logs

Download content flow logs

## Request

**Method:** `GET`
**Path:** `api/program/{programId}/contentFlow/{contentFlowId}/logs/download`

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
    path="api/program/{programId}/contentFlow/{contentFlowId}/logs/download",
    method="GET",
)
```

## Response

**Success:**
```json
{
  "redirect": "string"
}
```
