---
service: cm
tag: Programs
method: POST
path: api/tenant/{tenantId}/programs
operation_id: addProgram
---

# Create Program

Creates a program

## Request

**Method:** `POST`
**Path:** `api/tenant/{tenantId}/programs`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `tenantId` | path | string | Yes | — | Identifier of the tenant |

## Request Body

```json
{
  "name": "string",
  "type": "string",
  "capabilities": {
    "sandbox": true
  },
  "solutionNames": [
    "string"
  ],
  "goLive": {
    "plannedDate": "string",
    "actualDate": "string"
  }
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `name` | string | Yes | New program name |
| `type` | string | Yes |  |
| `capabilities` | object | No | Contains the program capabilities |
| `solutionNames` | array | No | List of solutions to be enabled on the new program. |
| `goLive` | object | No | Contains planned and actual go live dates of a program |

## Usage

```
api_request(
    service="cm",
    path="api/tenant/{tenantId}/programs",
    method="POST",
    body={"name": "string", "type": "string"},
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
