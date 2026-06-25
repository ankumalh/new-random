---
service: cm
tag: IP Allowlist
method: PUT
path: api/program/{programId}/ipAllowlist/{ipAllowlistId}
operation_id: updateIPAllowlist
---

# Update IP Allowlist

Updates an IP Allowlist for the program with specified values

## Request

**Method:** `PUT`
**Path:** `api/program/{programId}/ipAllowlist/{ipAllowlistId}`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | string | Yes | — | Identifier of the program |
| `ipAllowlistId` | path | string | Yes | — | Identifier of the IP Allowlist |

## Request Body

```json
{
  "name": "NewYork Office",
  "ipCidrSet": "[\"11.22.33.44/28\", \"99.88.77.66/32\"]"
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `name` | string | Yes | Name of the IP Allowed List |
| `ipCidrSet` | array | Yes | IP CIDR Set |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/ipAllowlist/{ipAllowlistId}",
    method="PUT",
    body={"name": "NewYork Office", "ipCidrSet": "[\"11.22.33.44/28\", \"99.88.77.66/32\"]"},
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
