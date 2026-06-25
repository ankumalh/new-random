---
service: cm
tag: Network infrastructure
method: GET
path: api/program/{programId}/networkInfrastructures
operation_id: getNetworkInfrastructures
---

# List Network Infrastructures

Lists all network infrastructures in an program

## Request

**Method:** `GET`
**Path:** `api/program/{programId}/networkInfrastructures`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | string | Yes | — | Identifier of the program |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/networkInfrastructures",
    method="GET",
)
```

## Response

**Success:**
```json
{
  "_totalNumberOfItems": 0,
  "_embedded": {
    "networkInfrastructures": []
  },
  "_links": {
    "next": {},
    "prev": {},
    "self": {}
  }
}
```
