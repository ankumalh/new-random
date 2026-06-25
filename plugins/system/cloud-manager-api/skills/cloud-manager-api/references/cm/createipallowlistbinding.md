---
service: cm
tag: IP Allowlist Binding
method: POST
path: api/program/{programId}/ipAllowlist/{ipAllowlistId}/bindings
operation_id: createIPAllowlistBinding
---

# Creates an IP Allowlist binding

Creates an IP Allowlist binding to an environment for a specific tier

## Request

**Method:** `POST`
**Path:** `api/program/{programId}/ipAllowlist/{ipAllowlistId}/bindings`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | string | Yes | — | Identifier of the program |
| `ipAllowlistId` | path | string | Yes | — | Identifier of the IP Allowlist |

## Request Body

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

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `id` | integer | No | Identifier of the IP Allowed List Binding to an Environment |
| `tier` | string | No | Tier of the environment. |
| `status` | string | No | Status of the binding. |
| `programId` | integer | No | Identifier of the program. |
| `ipAllowListId` | integer | No | Identifier of the IP allow list. |
| `environmentId` | integer | Yes | Identifier of the environment. |
| `_links` | object | No |  |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/ipAllowlist/{ipAllowlistId}/bindings",
    method="POST",
    body={"environmentId": 5},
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
