---
service: cm
tag: Tenants
method: GET
path: api/tenant/{tenantId}
operation_id: getTenant
---

# Get Tenant

Returns a tenant by its id

## Request

**Method:** `GET`
**Path:** `api/tenant/{tenantId}`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `tenantId` | path | string | Yes | — | Identifier of the tenant |

## Usage

```
api_request(
    service="cm",
    path="api/tenant/{tenantId}",
    method="GET",
)
```

## Response

**Success:**
```json
{
  "id": "14",
  "imsOrgId": "1AAA222B3C4444D55E666666@AdobeOrg",
  "imsTenantId": "acmeCorp",
  "description": "Description for acmeCorp",
  "status": "creating",
  "organisation": {
    "organizationName": "adobecloudmanager-acmeCorp",
    "status": "creating"
  },
  "_links": {
    "http://ns.adobe.com/adobecloud/rel/programs": {},
    "self": {}
  }
}
```
