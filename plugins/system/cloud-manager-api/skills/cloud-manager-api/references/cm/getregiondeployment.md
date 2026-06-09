---
service: cm
tag: Region Deployments
method: GET
path: api/program/{programId}/environment/{environmentId}/regionDeployments/{regionDeploymentId}
operation_id: getRegionDeployment
---

# Get Region Deployment

Return a region deployment by its id

## Request

**Method:** `GET`
**Path:** `api/program/{programId}/environment/{environmentId}/regionDeployments/{regionDeploymentId}`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | string | Yes | — | Identifier of the program |
| `environmentId` | path | string | Yes | — | Identifier of the environment |
| `regionDeploymentId` | path | string | Yes | — | Identifier of the regionDeployment |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/environment/{environmentId}/regionDeployments/{regionDeploymentId}",
    method="GET",
)
```

## Response

**Success:**
```json
{
  "cluster": "ethos13stageva7",
  "namespace": "ns-team-aem",
  "createdAt": "string",
  "updatedAt": "string",
  "id": "string",
  "environmentId": "string",
  "region": "va7",
  "integrations": {
    "blobStorage": {},
    "logStorage": {}
  },
  "status": "string",
  "type": "primary",
  "_links": {
    "http://ns.adobe.com/adobecloud/rel/flow": {},
    "http://ns.adobe.com/adobecloud/rel/kubernetesCluster": {},
    "http://ns.adobe.com/adobecloud/rel/kubernetesNamespace": {},
    "http://ns.adobe.com/adobecloud/rel/region": {},
    "self": {}
  }
}
```
