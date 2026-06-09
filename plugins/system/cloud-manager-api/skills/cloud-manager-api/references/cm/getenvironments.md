---
service: cm
tag: Environments
method: GET
path: api/program/{programId}/environments
operation_id: getEnvironments
---

# List Environments

Lists all environments in an program

## Request

**Method:** `GET`
**Path:** `api/program/{programId}/environments`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | string | Yes | — | Identifier of the program |
| `type` | query | string | No | — | Type of the environment Values: `dev`, `stage`, `prod`, `rde`, `preprod`. |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/environments",
    method="GET",
)
```

## Response

**Success:**
```json
{
  "_totalNumberOfItems": 0,
  "_embedded": {
    "environments": []
  },
  "_links": {
    "next": {},
    "prev": {},
    "self": {}
  }
}
```
