---
service: cm
tag: Tenants
method: GET
path: api/tenants
operation_id: getTenants
---

# List Tenants

Lists all tenants

## Request

**Method:** `GET`
**Path:** `api/tenants`

## Usage

```
api_request(
    service="cm",
    path="api/tenants",
    method="GET",
)
```

## Response

**Success:**
```json
{
  "_totalNumberOfItems": 0,
  "_embedded": {
    "tenants": []
  },
  "_links": {
    "next": {},
    "prev": {},
    "self": {}
  }
}
```
