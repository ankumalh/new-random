---
service: cm
tag: Domain Mappings - CDN Configurations
method: POST
path: api/program/{programId}/domain-mappings
operation_id: createDomainMapping
---

# Create domain mapping

Creates a domain mapping (CDN configuration) in this program

## Request

**Method:** `POST`
**Path:** `api/program/{programId}/domain-mappings`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | integer (int64) | Yes | — | Identifier of program |

## Request Body

```json
{
  "originId": 0,
  "domainId": 0,
  "certificateId": 0,
  "tier": "string",
  "originType": "string"
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `originId` | integer | Yes | Origin ID: EDS or Skyline Environment ID |
| `domainId` | integer | Yes | Domain ID |
| `certificateId` | integer | Yes | Certificate ID |
| `tier` | string | Yes | Type of the tier: PREVIEW or PUBLISH |
| `originType` | string | Yes | Type of the origin: EDS_SITE or SKYLINE_ENVIRONMENT |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/domain-mappings",
    method="POST",
    body={"originId": 0, "domainId": 0, "certificateId": 0, "tier": "string", "originType": "string"},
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
