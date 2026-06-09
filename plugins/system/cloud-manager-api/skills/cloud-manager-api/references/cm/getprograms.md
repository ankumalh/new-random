---
service: cm
tag: Programs
method: GET
path: api/programs
operation_id: getPrograms
---

# Lists Programs

This API is deprecated and should no longer be used. Please use the [Lists Programs for Tenant API](#operation/getProgramsForTenant) instead.

## Request

**Method:** `GET`
**Path:** `api/programs`

## Usage

```
api_request(
    service="cm",
    path="api/programs",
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
