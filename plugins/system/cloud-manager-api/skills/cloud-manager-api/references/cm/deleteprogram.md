---
service: cm
tag: Programs
method: DELETE
path: api/program/{programId}
operation_id: deleteProgram
---

# Delete Program

Delete an program

## Request

**Method:** `DELETE`
**Path:** `api/program/{programId}`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | string | Yes | — | Identifier of the program |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}",
    method="DELETE",
)
```

## Response

**Success:**
```json
{
  "id": "14",
  "name": "AcmeCorp Main Site",
  "enabled": true,
  "tenantId": "acmeCorp",
  "imsOrgId": "6522A55453334E247F120101@AdobeOrg",
  "status": "string",
  "type": "aem_cloud_service",
  "capabilities": {
    "sandbox": true
  },
  "createdAt": "string",
  "updatedAt": "string",
  "_links": {
    "http://ns.adobe.com/adobecloud/rel/pipelines": {},
    "http://ns.adobe.com/adobecloud/rel/environments": {},
    "http://ns.adobe.com/adobecloud/rel/repositories": {},
    "http://ns.adobe.com/adobecloud/rel/ipAllowlists": {},
    "http://ns.adobe.com/adobecloud/rel/certificates": {},
    "http://ns.adobe.com/adobecloud/rel/tenant": {},
    "http://ns.adobe.com/adobecloud/rel/networkInfrastructures": {},
    "http://ns.adobe.com/adobecloud/rel/regions": {},
    "self": {}
  }
}
```
