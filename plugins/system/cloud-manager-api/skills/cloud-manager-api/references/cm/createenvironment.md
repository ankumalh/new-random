---
service: cm
tag: Environments
method: POST
path: api/program/{programId}/environments
operation_id: createEnvironment
---

# Create or clone Environment

Create Environment

## Request

**Method:** `POST`
**Path:** `api/program/{programId}/environments`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | string | Yes | — | Identifier of the program |

## Request Body

```json
{
  "name": "acme-dev1",
  "type": "string",
  "region": "va7",
  "description": "This is our primary development environment"
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `name` | string | Yes | Name of the environment |
| `type` | string | Yes |  |
| `region` | string | Yes | Region to create the environment. |
| `description` | string | No | Description of the environment |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/environments",
    method="POST",
    body={"name": "acme-dev1", "type": "string", "region": "va7"},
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
