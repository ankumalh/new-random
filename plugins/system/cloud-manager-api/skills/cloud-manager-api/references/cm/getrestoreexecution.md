---
service: cm
tag: Environment Restore From Backup
method: GET
path: api/program/{programId}/environment/{environmentId}/restoreExecution/{restoreId}
operation_id: getRestoreExecution
---

# Get Restore Execution

Returns a restore execution by its id (Cloud Service only)

## Request

**Method:** `GET`
**Path:** `api/program/{programId}/environment/{environmentId}/restoreExecution/{restoreId}`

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
    path="api/program/{programId}/environment/{environmentId}/restoreExecution/{restoreId}",
    method="GET",
)
```

## Response

**Success:**
```json
{
  "id": "string",
  "programId": "14",
  "environmentId": "14",
  "status": "not_started",
  "errorDetails": {
    "errorCode": "string",
    "publicDetails": {},
    "message": "string"
  },
  "environmentDetailsAtSnapshotDate": {
    "releaseId": "string",
    "repositoryId": "string",
    "repositoryName": "string",
    "branch": "string",
    "commitSha": "string",
    "repositoryUrl": "string",
    "timestamp": 0
  },
  "environmentDetailsAtRestoreDate": {
    "releaseId": "string",
    "repositoryId": "string",
    "repositoryName": "string",
    "branch": "string",
    "commitSha": "string",
    "repositoryUrl": "string",
    "timestamp": 0
  },
  "createdAt": "string",
  "updatedAt": "string",
  "_links": {
    "http://ns.adobe.com/adobecloud/rel/environment": {},
    "http://ns.adobe.com/adobecloud/rel/flow": {},
    "http://ns.adobe.com/adobecloud/rel/program": {},
    "http://ns.adobe.com/adobecloud/rel/restoreExecution/logs/download": {},
    "self": {}
  }
}
```
