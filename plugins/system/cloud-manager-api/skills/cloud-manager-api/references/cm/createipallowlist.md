---
service: cm
tag: IP Allowlist
method: POST
path: api/program/{programId}/ipAllowlists
operation_id: createIPAllowlist
---

# Creates an IP Allowlist

Creates an IP Allowlist for the program with specified values

## Request

**Method:** `POST`
**Path:** `api/program/{programId}/ipAllowlists`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | string | Yes | — | Identifier of the program |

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
    path="api/program/{programId}/ipAllowlists",
    method="POST",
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
