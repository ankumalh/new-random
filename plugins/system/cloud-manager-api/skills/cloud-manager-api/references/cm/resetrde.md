---
service: cm
tag: Rapid Development Environments
method: PUT
path: api/program/{programId}/environment/{environmentId}/reset
operation_id: resetRde
---

# Reset Rapid Development Environment

Reset Rapid Development Environment. Also updates the RDE to the latest AEM release.

## Request

**Method:** `PUT`
**Path:** `api/program/{programId}/environment/{environmentId}/reset`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | string | Yes | — | Identifier of the program |
| `environmentId` | path | string | Yes | — | Identifier of the environment |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/environment/{environmentId}/reset",
    method="PUT",
)
```
