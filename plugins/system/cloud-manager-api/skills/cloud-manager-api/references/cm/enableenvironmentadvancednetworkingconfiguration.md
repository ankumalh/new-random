---
service: cm
tag: Environment Advanced Networking Configuration
method: PUT
path: api/program/{programId}/environment/{environmentId}/advancedNetworking
operation_id: enableEnvironmentAdvancedNetworkingConfiguration
---

# Enable Environment Advanced Networking Configuration

Enable an environment advanced networking configuration by its id

## Request

**Method:** `PUT`
**Path:** `api/program/{programId}/environment/{environmentId}/advancedNetworking`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | string | Yes | — | Identifier of the program |
| `environmentId` | path | string | Yes | — | Identifier of the environment |

## Request Body

```json
{
  "nonProxyHosts": [
    "*.example.com",
    "*.example.net"
  ],
  "portForwards": [
    {}
  ]
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `nonProxyHosts` | array | No | A list of hosts that should be reached directly, bypassing the special VPN or egress routing. The patterns may start or end with a ''*'' for wildcards. |
| `portForwards` | array | No | List of port forwarding rules |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/environment/{environmentId}/advancedNetworking",
    method="PUT",
    body={"nonProxyHosts": ["*.example.com", "*.example.net"], "portForwards": [{}]},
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
