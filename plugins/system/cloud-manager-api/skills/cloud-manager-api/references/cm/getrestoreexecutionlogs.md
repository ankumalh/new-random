---
service: cm
tag: Environment Restore From Backup
method: GET
path: api/program/{programId}/environment/{environmentId}/restoreExecution/{restoreId}/logs
operation_id: getRestoreExecutionLogs
---

# Get Restore Execution Logs

Gets the logs of a Restore Execution (Cloud Service only)

## Request

**Method:** `GET`
**Path:** `api/program/{programId}/environment/{environmentId}/restoreExecution/{restoreId}/logs`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | string | Yes | — | Identifier of the program |
| `environmentId` | path | string | Yes | — | Identifier of the environment |
| `restoreId` | path | string | Yes | — | Identifier of the restore execution |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/environment/{environmentId}/restoreExecution/{restoreId}/logs",
    method="GET",
)
```
