---
service: cm
tag: Region Deployments
method: PATCH
path: api/program/{programId}/environment/{environmentId}/regionDeployments
operation_id: patchRegionDeployment
---

# Patch Region Deployment

Remove region deployments from an environment

## Request

**Method:** `PATCH`
**Path:** `api/program/{programId}/environment/{environmentId}/regionDeployments`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | string | Yes | — | Identifier of the application |
| `environmentId` | path | string | Yes | — | Identifier of the environment |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/environment/{environmentId}/regionDeployments",
    method="PATCH",
    body=[{"id": "string", "status": "TO_DELETE"}],
)
```
