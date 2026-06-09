---
service: cm
tag: Domain
method: POST
path: api/program/{programId}/domain/{domain-id}/validation
operation_id: domainValidationToken
---

# Creates validation token

Creates a validation token in order to establish the ownership of the domain

## Request

**Method:** `POST`
**Path:** `api/program/{programId}/domain/{domain-id}/validation`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | string | Yes | — | Identifier of program id |
| `domain-id` | path | string | Yes | — | Identifier of domain id |

## Request Body

```json
{
  "validationType": "acme"
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `validationType` | string | No | Type of the validation |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/domain/{domain-id}/validation",
    method="POST",
    body={"validationType": "acme"},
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
