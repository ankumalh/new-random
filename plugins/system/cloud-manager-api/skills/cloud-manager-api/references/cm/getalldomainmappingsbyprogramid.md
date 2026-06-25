---
service: cm
tag: Domain Mappings - CDN Configurations
method: GET
path: api/program/{programId}/domain-mappings
operation_id: getAllDomainMappingsByProgramId
---

# List of domain mappings

Gets the list of domain mappings from this program.

## Request

**Method:** `GET`
**Path:** `api/program/{programId}/domain-mappings`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | integer (int64) | Yes | — | Identifier of program |
| `originId` | query | integer (int64) | No | — | Filtering by origin ID |
| `certificateId` | query | integer (int64) | No | — | Filtering by certificateId |
| `domainId` | query | integer (int64) | No | — | Filtering by domainId |
| `status` | query | string | No | — | Filtering by status separated by comma |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/domain-mappings",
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
