---
service: cm
tag: Region Deployments
method: GET
path: api/program/{programId}/environment/{environmentId}/regionDeployments
operation_id: getRegionDeployments
---

# Get Region Deployments

List the region deployments for an environment

## Request

**Method:** `GET`
**Path:** `api/program/{programId}/environment/{environmentId}/regionDeployments`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | string | Yes | — | Identifier of the program |
| `environmentId` | path | string | Yes | — | Identifier of the environment |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/environment/{environmentId}/regionDeployments",
    method="GET",
)
```

## Response

**Success:**
```json
{
  "_totalNumberOfItems": 0,
  "_embedded": {
    "regionDeployments": []
  },
  "_links": {
    "next": {},
    "prev": {},
    "self": {}
  }
}
```
