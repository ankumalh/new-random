---
service: cm
tag: Environment Advanced Networking Configuration
method: GET
path: api/program/{programId}/environment/{environmentId}/advancedNetworking
operation_id: getEnvironmentAdvancedNetworkingConfigurationList
---

# Get Environment Advanced Networking Configurations

Returns environment advanced networking configurations by its id

## Request

**Method:** `GET`
**Path:** `api/program/{programId}/environment/{environmentId}/advancedNetworking`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | string | Yes | — | Identifier of the program |
| `environmentId` | path | string | Yes | — | Identifier of the environment |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/environment/{environmentId}/advancedNetworking",
    method="GET",
)
```

## Response

**Success:**
```json
{
  "_totalNumberOfItems": 0,
  "_embedded": {
    "networkingConfigurations": []
  },
  "_links": {
    "next": {},
    "prev": {},
    "self": {}
  }
}
```
