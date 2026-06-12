---
service: cm
tag: SSL Certificates
method: DELETE
path: api/program/{programId}/certificate/{certificateId}
operation_id: deleteCertificate
---

# Delete certificate

Deletes a certificate from this program

## Request

**Method:** `DELETE`
**Path:** `api/program/{programId}/certificate/{certificateId}`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | integer (int64) | Yes | — | Identifier of the program |
| `certificateId` | path | integer (int64) | Yes | — | Identifier of the certificate |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/certificate/{certificateId}",
    method="DELETE",
)
```

## Response

**Success:**
```json
{
  "id": 0,
  "sslCertificateType": "string",
  "sslCertificateStatus": "string",
  "programId": 14,
  "serialNumber": "string",
  "name": "Certificate Name Example",
  "issuer": "string",
  "expireAt": 0,
  "commonName": "string",
  "subjectAlternativeNames": [
    "string"
  ],
  "certificate": "string",
  "chain": "string",
  "createdAt": 0,
  "updatedAt": 0,
  "_links": {
    "self": {}
  }
}
```
