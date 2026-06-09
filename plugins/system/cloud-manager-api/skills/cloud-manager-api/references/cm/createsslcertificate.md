---
service: cm
tag: SSL Certificates
method: POST
path: api/program/{programId}/certificates
operation_id: createSslCertificate
---

# Add SSL certificate

Adds a customer-managed certificate in this program

## Request

**Method:** `POST`
**Path:** `api/program/{programId}/certificates`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | integer (int64) | Yes | — | Identifier of the program |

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
    path="api/program/{programId}/certificates",
    method="POST",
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
