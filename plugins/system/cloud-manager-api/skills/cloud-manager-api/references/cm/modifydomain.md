---
service: cm
tag: Domain
method: PUT
path: api/program/{programId}/domain/{domain-id}
operation_id: modifyDomain
---

# Update domain

Updates a domain with specified values

## Request

**Method:** `PUT`
**Path:** `api/program/{programId}/domain/{domain-id}`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | string | Yes | — | Identifier of program id |
| `domain-id` | path | string | Yes | — | Identifier of domain id |

## Request Body

```json
{
  "label": "any string"
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `label` | string | Yes | Domain label |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/domain/{domain-id}",
    method="PUT",
    body={"label": "any string"},
)
```

## Response

**Success:**
```json
{
  "deleted": true,
  "id": 0,
  "domainName": "customer.domain.com",
  "label": "string",
  "programId": 0,
  "createdAt": 0,
  "updatedAt": 0,
  "deletedAt": 0,
  "acmeValidationStatus": "NOT_VERIFIED",
  "adobeValidationStatus": "NOT_VERIFIED",
  "acmeValidationToken": "string",
  "adobeValidationToken": "string"
}
```
