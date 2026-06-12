---
service: cm
tag: Environments
method: GET
path: api/program/{programId}/environment/{environmentId}
operation_id: getEnvironment
---

# Get Environment

Returns an environment by its id

## Request

**Method:** `GET`
**Path:** `api/program/{programId}/environment/{environmentId}`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | string | Yes | — | Identifier of the program |
| `environmentId` | path | string | Yes | — | Identifier of the environment |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/environment/{environmentId}",
    method="GET",
)
```

## Response

**Success:**
```json
{
  "id": "string",
  "programId": "14",
  "name": "AcmeCorp Dev1 Environment",
  "description": "This is our primary development environment",
  "type": "dev",
  "status": "creating",
  "region": "va7",
  "availableLogOptions": [
    {}
  ],
  "_links": {
    "http://ns.adobe.com/adobecloud/rel/program": {},
    "http://ns.adobe.com/adobecloud/rel/pipeline": {},
    "http://ns.adobe.com/adobecloud/rel/author": {},
    "http://ns.adobe.com/adobecloud/rel/publish": {},
    "http://ns.adobe.com/adobecloud/rel/preview": {},
    "http://ns.adobe.com/adobecloud/rel/developerConsole": {},
    "http://ns.adobe.com/adobecloud/rel/logs": {},
    "http://ns.adobe.com/adobecloud/rel/variables": {},
    "http://ns.adobe.com/adobecloud/rel/advancedNetworking": {},
    "self": {}
  }
}
```
