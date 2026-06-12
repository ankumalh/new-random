---
service: cm
tag: Regions
method: GET
path: api/program/{programId}/regions
operation_id: getProgramRegions
---

# Lists Regions

Returns all Regions that can be used to create environments for this program.

## Request

**Method:** `GET`
**Path:** `api/program/{programId}/regions`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | string | Yes | — | Identifier of the program |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/regions",
    method="GET",
)
```

## Response

**Success:**
```json
{
  "_totalNumberOfItems": 0,
  "_embedded": {
    "regions": []
  },
  "_links": {
    "next": {},
    "prev": {},
    "self": {}
  }
}
```
