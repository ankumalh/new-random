---
service: cm
tag: Network infrastructure
method: DELETE
path: api/program/{programId}/networkInfrastructure/{networkInfrastructureId}
operation_id: deleteNetworkInfrastructure
---

# Delete network infrastructure

Deletes an existing network infrastructure

## Request

**Method:** `DELETE`
**Path:** `api/program/{programId}/networkInfrastructure/{networkInfrastructureId}`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | string | Yes | — | Identifier of the program |
| `networkInfrastructureId` | path | string | Yes | — | Identifier of the network infrastructure |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/networkInfrastructure/{networkInfrastructureId}",
    method="DELETE",
)
```

## Response

**Success:**
```json
{
  "kind": "string",
  "id": "string",
  "programId": "14",
  "status": "creating",
  "region": "va6",
  "isPrimaryRegion": true,
  "created": "string",
  "updated": "string",
  "addressSpace": [
    "string"
  ],
  "dns": {
    "resolvers": []
  },
  "connections": [
    {}
  ],
  "statusDetails": {
    "errorCode": "string",
    "publicDetails": {},
    "message": "string"
  },
  "_links": {
    "http://ns.adobe.com/adobecloud/rel/program": {},
    "self": {}
  }
}
```
