---
service: cm
tag: IP Allowlist Binding
method: DELETE
path: api/program/{programId}/ipAllowlist/{ipAllowlistId}/binding/{ipAllowlistBindingId}
operation_id: deleteIPAllowlistBinding
---

# Delete IP Allowlist binding

Deletes the IP Allowlist binding for the program and IP Allowlist id

## Request

**Method:** `DELETE`
**Path:** `api/program/{programId}/ipAllowlist/{ipAllowlistId}/binding/{ipAllowlistBindingId}`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | string | Yes | — | Identifier of the program |
| `ipAllowlistId` | path | string | Yes | — | Identifier of the IP Allowlist |
| `ipAllowlistBindingId` | path | string | Yes | — | Identifier of the IP Allowlist binding |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/ipAllowlist/{ipAllowlistId}/binding/{ipAllowlistBindingId}",
    method="DELETE",
)
```
