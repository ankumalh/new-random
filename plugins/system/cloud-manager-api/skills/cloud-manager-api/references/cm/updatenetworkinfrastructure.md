---
service: cm
tag: Network infrastructure
method: PUT
path: api/program/{programId}/networkInfrastructure/{networkInfrastructureId}
operation_id: updateNetworkInfrastructure
---

# Update network infrastructure

Updates an existing network infrastructure

## Request

**Method:** `PUT`
**Path:** `api/program/{programId}/networkInfrastructure/{networkInfrastructureId}`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | string | Yes | — | Identifier of the program |
| `networkInfrastructureId` | path | string | Yes | — | Identifier of the network infrastructure |

## Request Body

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

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `kind` | string | Yes | Kind of the infrastructure |
| `id` | string | No | id |
| `programId` | string | No | Identifier of the program. Unique within the space. |
| `status` | string | No | Status of the network configuration |
| `region` | string | Yes | Region to create the infrastructure. Use your primary region, whose identifier can be retrieved from the [List Regions endpoint](#operation/getProgramRegions). |
| `isPrimaryRegion` | boolean | No | Boolean property to mark whether network infrastructure being created is for primary region or not. |
| `created` | string | No | Creation date |
| `updated` | string | No | Last modification date |
| `addressSpace` | array | No | A list of CIDRs. It can only be one /26 CIDR (64 IP addresses) or bigger IP range in the customer space. Cannot be changed later. Only applicable to VPN. |
| `dns` | object | No | DNS Information. Only applicable to VPN infrastructures. |
| `connections` | array | No | List of VPN connections |
| `statusDetails` | object | No |  |
| `_links` | object | No |  |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/networkInfrastructure/{networkInfrastructureId}",
    method="PUT",
    body={"kind": "string", "region": "va6"},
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
