---
service: cm
tag: Environments
method: GET
path: api/program/{programId}/environment/{environmentId}/logs
operation_id: getEnvironmentLogs
---

# Get Environment Logs

List all logs available in environment

## Request

**Method:** `GET`
**Path:** `api/program/{programId}/environment/{environmentId}/logs`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | string | Yes | — | Identifier of the program |
| `environmentId` | path | string | Yes | — | Identifier of the environment |
| `service` | query | array | Yes | — | Names of services |
| `name` | query | array | Yes | — | Names of log |
| `days` | query | integer (int32) | Yes | — | number of days for which logs are required |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/environment/{environmentId}/logs",
    method="GET",
)
```

## Response

**Success:**
```json
{
  "service": "author",
  "name": "aemerror",
  "days": 2,
  "_links": {
    "http://ns.adobe.com/adobecloud/rel/program": {},
    "self": {}
  },
  "_embedded": {
    "downloads": []
  }
}
```
