---
service: cm
tag: Variables
method: PATCH
path: api/program/{programId}/environment/{environmentId}/variables
operation_id: patchEnvironmentVariables
---

# Patch User Environment Variables

Modify multiple environment variables (Cloud Service only). To delete a variable, include it with an empty value.

## Request

**Method:** `PATCH`
**Path:** `api/program/{programId}/environment/{environmentId}/variables`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | string | Yes | — | Identifier of the program |
| `environmentId` | path | string | Yes | — | Identifier of the environment |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/environment/{environmentId}/variables",
    method="PATCH",
    body=[{"name": "MY_VAR1", "value": "myValue", "type": "string", "service": "author"}],
)
```
