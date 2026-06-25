---
service: cm
tag: Domain
method: DELETE
path: api/program/{programId}/domain/{domain-id}
operation_id: deleteDomain
---

# Delete domain

Delete a domain from this program

## Request

**Method:** `DELETE`
**Path:** `api/program/{programId}/domain/{domain-id}`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | string | Yes | — | Identifier of program id |
| `domain-id` | path | string | Yes | — | Identifier of domain id |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/domain/{domain-id}",
    method="DELETE",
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
