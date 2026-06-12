---
service: cm
tag: IP Allowlist
method: GET
path: api/program/{programId}/ipAllowlist/{ipAllowlistId}
operation_id: getIPAllowlist
---

# Get IP Allowlist

Returns an IP Allowlist based on program and id

## Request

**Method:** `GET`
**Path:** `api/program/{programId}/ipAllowlist/{ipAllowlistId}`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | string | Yes | — | Identifier of the program |
| `ipAllowlistId` | path | string | Yes | — | Identifier of the IP Allowlist |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/ipAllowlist/{ipAllowlistId}",
    method="GET",
)
```

## Response

**Success:**
```json
{
  "id": 14,
  "name": "NewYork Office",
  "programId": 22,
  "ipCidrSet": "[\"11.22.33.44/28\", \"99.88.77.66/32\"]",
  "bindings": [
    {}
  ],
  "_links": {
    "http://ns.adobe.com/adobecloud/rel/ipAllowlistBindings": {},
    "http://ns.adobe.com/adobecloud/rel/program": {},
    "self": {}
  }
}
```
