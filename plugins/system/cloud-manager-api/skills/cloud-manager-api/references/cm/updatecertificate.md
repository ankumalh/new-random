---
service: cm
tag: SSL Certificates
method: PUT
path: api/program/{programId}/certificate/{certificateId}
operation_id: updateCertificate
---

# Update certificate

Updates a certificate in this program

## Request

**Method:** `PUT`
**Path:** `api/program/{programId}/certificate/{certificateId}`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | integer (int64) | Yes | — | Identifier of the program |
| `certificateId` | path | integer (int64) | Yes | — | Identifier of the certificate |

## Request Body

```json
{
  "name": "string",
  "certificate": "string",
  "privateKey": {
    "value": "string"
  },
  "chain": "string"
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `name` | string | Yes | The name of the new SSL Certificate. |
| `certificate` | string | Yes | The PEM-encoded certificate. |
| `privateKey` | object | Yes | The PEM-encoded private key. |
| `chain` | string | Yes | The PEM-encoded certificate chain. |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/certificate/{certificateId}",
    method="PUT",
    body={"name": "string", "certificate": "string", "privateKey": {"value": "string"}, "chain": "string"},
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
