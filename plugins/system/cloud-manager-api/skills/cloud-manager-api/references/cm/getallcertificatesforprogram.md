---
service: cm
tag: SSL Certificates
method: GET
path: api/program/{programId}/certificates
operation_id: getAllCertificatesForProgram
---

# Get all certificates

Gets the list of certificates from this program

## Request

**Method:** `GET`
**Path:** `api/program/{programId}/certificates`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | integer (int64) | Yes | — | Identifier of the program |
| `start` | query | string | No | 0 | Pagination start parameter |
| `limit` | query | integer (int32) | No | 20 | Pagination limit parameter |
| `status` | query | string | No | — | Filter statuses separated by comma Values: `VALID`, `PENDING`, `EXPIRED`. |
| `name` | query | string | No | — | Certificate name |
| `sslCertificateType` | query | string | No | — | Certificate types separated by comma. Values: `DV`, `EV`, `OV`. |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/certificates",
    method="GET",
)
```

## Response

**Success:**
```json
{
  "_totalNumberOfItems": 0,
  "_page": {
    "start": 0,
    "limit": 0,
    "next": 0,
    "prev": 0,
    "orderBy": "string",
    "property": [],
    "type": "string"
  },
  "_embedded": {
    "certificates": []
  },
  "_links": {
    "next": {},
    "page": {},
    "prev": {},
    "self": {}
  }
}
```
