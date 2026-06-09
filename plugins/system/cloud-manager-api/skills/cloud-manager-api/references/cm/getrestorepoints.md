---
service: cm
tag: Environment Restore From Backup
method: GET
path: api/program/{programId}/environment/{environmentId}/restorePoints
operation_id: getRestorePoints
---

# Get Restore Points

List the backups available for this environment (Cloud Service only)

## Request

**Method:** `GET`
**Path:** `api/program/{programId}/environment/{environmentId}/restorePoints`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | string | Yes | — | Identifier of the program |
| `environmentId` | path | string | Yes | — | Identifier of the environment |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/environment/{environmentId}/restorePoints",
    method="GET",
)
```

## Response

**Success:**
```json
{
  "_totalNumberOfItems": 0,
  "_embedded": {
    "restorePointsDetails": []
  },
  "_links": {
    "next": {},
    "prev": {},
    "self": {}
  }
}
```
