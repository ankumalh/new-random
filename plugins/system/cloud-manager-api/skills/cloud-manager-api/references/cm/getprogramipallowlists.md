---
service: cm
tag: IP Allowlist
method: GET
path: api/program/{programId}/ipAllowlists
operation_id: getProgramIPAllowlists
---

# Lists IP Allowlists

Returns all IP Allowlists that are defined for this program

## Request

**Method:** `GET`
**Path:** `api/program/{programId}/ipAllowlists`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | string | Yes | — | Identifier of the program |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/ipAllowlists",
    method="GET",
)
```

## Response

**Success:**
```json
{
  "_totalNumberOfItems": 0,
  "_embedded": {
    "ipAllowlists": []
  },
  "_links": {
    "next": {},
    "prev": {},
    "self": {}
  }
}
```
