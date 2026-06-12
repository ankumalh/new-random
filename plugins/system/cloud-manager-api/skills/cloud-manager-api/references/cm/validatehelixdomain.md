---
service: cm
tag: Domain Mappings - CDN Configurations
method: PUT
path: api/program/{programId}/domain-mapping/{domainMappingId}/verify
operation_id: validateHelixDomain
---

# Check if customer made the required DNS changes

Check if customer made the required DNS changes in order to route traffic from the domain

## Request

**Method:** `PUT`
**Path:** `api/program/{programId}/domain-mapping/{domainMappingId}/verify`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | integer (int64) | Yes | — | Identifier of program |
| `domainMappingId` | path | integer (int64) | Yes | — | Identifier of domain mapping |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/domain-mapping/{domainMappingId}/verify",
    method="PUT",
)
```

## Response

**Success:**
```json
{
  "domainMappingId": 0,
  "programId": 0,
  "originId": 0,
  "domainMappingStatus": "string",
  "domainName": "string",
  "originType": "string",
  "tier": "string",
  "domainId": 0,
  "certificateId": 0,
  "createdAt": 0,
  "updatedAt": 0,
  "deletedAt": 0
}
```
