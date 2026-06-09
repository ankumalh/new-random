---
service: cm
tag: Domain Mappings - CDN Configurations
method: GET
path: api/program/{programId}/site/{siteId}/domain-mappings
operation_id: getAllDomainMappingsByProgramIdAndSiteId
---

# List of domain mappings by EDS site

Get the list of domain mappings for the specified EDS site ID.

## Request

**Method:** `GET`
**Path:** `api/program/{programId}/site/{siteId}/domain-mappings`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | integer (int64) | Yes | — | Identifier of program |
| `siteId` | path | integer (int64) | Yes | — | Identifier of EDS site |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/site/{siteId}/domain-mappings",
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
