---
service: cm
tag: Domain
method: POST
path: api/program/{programId}/domains
operation_id: createDomain
---

# Create domain

Creates a domain in this program

## Request

**Method:** `POST`
**Path:** `api/program/{programId}/domains`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | string | Yes | — | Identifier of program |

## Request Body

```json
{
  "domainName": "customer.domain.com"
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `domainName` | string | No | Name of the domain name |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/domains",
    method="POST",
    body={"domainName": "customer.domain.com"},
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
