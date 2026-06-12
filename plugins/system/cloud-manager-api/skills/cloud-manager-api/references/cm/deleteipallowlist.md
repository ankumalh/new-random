---
service: cm
tag: IP Allowlist
method: DELETE
path: api/program/{programId}/ipAllowlist/{ipAllowlistId}
operation_id: deleteIPAllowlist
---

# Delete IP Allowlist

Deletes the IP Allowlist for the program

## Request

**Method:** `DELETE`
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
    method="DELETE",
)
```
