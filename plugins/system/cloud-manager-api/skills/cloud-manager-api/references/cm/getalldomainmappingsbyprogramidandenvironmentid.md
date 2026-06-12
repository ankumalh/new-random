---
service: cm
tag: Domain Mappings - CDN Configurations
method: GET
path: api/program/{programId}/environment/{environmentId}/domain-mappings
operation_id: getAllDomainMappingsByProgramIdAndEnvironmentId
---

# List of domain mappings by environment

Gets the list of domain mappings for the specified environment ID.

## Request

**Method:** `GET`
**Path:** `api/program/{programId}/environment/{environmentId}/domain-mappings`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | integer (int64) | Yes | — | Identifier of program |
| `environmentId` | path | integer (int64) | Yes | — | Identifier of environment |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/environment/{environmentId}/domain-mappings",
    method="GET",
)
```

## Response

**Success:**
```json
{
  "totalNumberOfItems": 0,
  "domainMappings": [
    {}
  ]
}
```
