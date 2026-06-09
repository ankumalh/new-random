---
service: cm
tag: Environment Restore From Backup
method: PUT
path: api/program/{programId}/environment/{environmentId}/restoreExecution
operation_id: restoreExecution
---

# Start a Restore Execution

Start a Restore from Backup execution (Cloud Service only)

## Request

**Method:** `PUT`
**Path:** `api/program/{programId}/environment/{environmentId}/restoreExecution`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | string | Yes | — | Identifier of the program |
| `environmentId` | path | string | Yes | — | Identifier of the environment |

## Request Body

```json
{
  "pointInTimeInMillis": "string"
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `pointInTimeInMillis` | string | Yes | Desired point in time |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/environment/{environmentId}/restoreExecution",
    method="PUT",
    body={"pointInTimeInMillis": "string"},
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
