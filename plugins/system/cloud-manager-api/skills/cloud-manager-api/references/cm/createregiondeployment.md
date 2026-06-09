---
service: cm
tag: Region Deployments
method: POST
path: api/program/{programId}/environment/{environmentId}/regionDeployments
operation_id: createRegionDeployment
---

# Create Region Deployment

Add region deployments in an environment

## Request

**Method:** `POST`
**Path:** `api/program/{programId}/environment/{environmentId}/regionDeployments`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | string | Yes | — | Identifier of the program |
| `environmentId` | path | string | Yes | — | Identifier of an environment |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/environment/{environmentId}/regionDeployments",
    method="POST",
    body=[{"region": "va7"}],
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
