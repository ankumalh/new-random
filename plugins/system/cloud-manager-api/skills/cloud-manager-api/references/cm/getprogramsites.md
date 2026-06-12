---
service: cm
tag: EDS Sites
method: GET
path: api/program/{programId}/sites
operation_id: getProgramSites
---

# Get All Sites by programId



## Request

**Method:** `GET`
**Path:** `api/program/{programId}/sites`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | string | Yes | — |  |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/sites",
    method="GET",
)
```

## Response

**Success:**
```json
{
  "_totalNumberOfItems": 0,
  "_embedded": {
    "sites": []
  },
  "_links": {
    "self": {}
  }
}
```
