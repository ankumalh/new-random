---
service: cm
tag: Domain Mappings - CDN Configurations
method: PUT
path: api/program/{programId}/domain-mapping/{domainMappingId}
operation_id: updateDomainMapping
---

# Update domain mapping

Updates a domain mapping with the specified values

## Request

**Method:** `PUT`
**Path:** `api/program/{programId}/domain-mapping/{domainMappingId}`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | integer (int64) | Yes | — | Identifier of program |
| `domainMappingId` | path | integer (int64) | Yes | — | Identifier of domain mapping |

## Request Body

```json
{
  "certificateId": 0,
  "tier": "string"
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `certificateId` | integer | Yes | Certificate ID |
| `tier` | string | Yes | Type of tier: PREVIEW or PUBLISH |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/domain-mapping/{domainMappingId}",
    method="PUT",
    body={"certificateId": 0, "tier": "string"},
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
