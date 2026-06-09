---
service: cm
tag: IP Allowlist Binding
method: GET
path: api/program/{programId}/ipAllowlist/{ipAllowlistId}/bindings
operation_id: getIPAllowlistBindings
---

# Lists IP Allowlist bindings

Returns all IP Allowlists bindings for an IpAllowList of a program

## Request

**Method:** `GET`
**Path:** `api/program/{programId}/ipAllowlist/{ipAllowlistId}/bindings`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | string | Yes | — | Identifier of the program |
| `ipAllowlistId` | path | string | Yes | — | Identifier of the IP Allowlist |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/ipAllowlist/{ipAllowlistId}/bindings",
    method="GET",
)
```

## Response

**Success:**
```json
{
  "_totalNumberOfItems": 0,
  "ipAllowlistId": "string",
  "_embedded": {
    "ipAllowlistBindings": []
  },
  "_links": {
    "next": {},
    "prev": {},
    "self": {}
  }
}
```
