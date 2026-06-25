---
service: cm
tag: IP Allowlist Binding
method: GET
path: api/program/{programId}/ipAllowlist/{ipAllowlistId}/binding/{ipAllowlistBindingId}
operation_id: getIPAllowlistBinding
---

# Get IP Allowlist binding

Returns an IP Allowlist binding based on program and IP allowlist id

## Request

**Method:** `GET`
**Path:** `api/program/{programId}/ipAllowlist/{ipAllowlistId}/binding/{ipAllowlistBindingId}`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | string | Yes | — | Identifier of the program |
| `ipAllowlistId` | path | string | Yes | — | Identifier of the IP Allowlist |
| `ipAllowlistBindingId` | path | string | Yes | — | Identifier of the IP Allowlist Binding |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/ipAllowlist/{ipAllowlistId}/binding/{ipAllowlistBindingId}",
    method="GET",
)
```

## Response

**Success:**
```json
{
  "id": 14,
  "tier": "publish",
  "status": "NOT_STARTED",
  "programId": 22,
  "ipAllowListId": 17,
  "environmentId": 5,
  "_links": {
    "http://ns.adobe.com/adobecloud/rel/program": {},
    "http://ns.adobe.com/adobecloud/rel/ipAllowList": {},
    "self": {}
  }
}
```
