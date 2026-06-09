---
service: cm
tag: Programs
method: GET
path: api/tenant/{tenantId}/programs
operation_id: getProgramsForTenant
---

# Lists Programs for Tenant

Returns all programs defined for tenant.

## Request

**Method:** `GET`
**Path:** `api/tenant/{tenantId}/programs`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `tenantId` | path | string | Yes | — | Identifier of the tenant |

## Usage

```
api_request(
    service="cm",
    path="api/tenant/{tenantId}/programs",
    method="GET",
)
```

## Response

**Success:**
```json
{
  "_totalNumberOfItems": 0,
  "_page": {
    "start": 0,
    "limit": 0,
    "next": 0,
    "prev": 0,
    "orderBy": "string",
    "property": [],
    "type": "string"
  },
  "_embedded": {
    "programs": []
  },
  "_links": {
    "next": {},
    "page": {},
    "prev": {},
    "self": {}
  }
}
```
