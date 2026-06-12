---
service: cm
tag: SSL Certificates
method: POST
path: api/program/{programId}/dv-certificates
operation_id: createDvCertificate
---

# Create DV certificate

Initiates the creation of a DV certificate in this program

## Request

**Method:** `POST`
**Path:** `api/program/{programId}/dv-certificates`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | integer (int64) | Yes | — | Identifier of the program |

## Request Body

```json
{
  "name": "my-cert",
  "domainIds": [
    0
  ]
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `name` | string | No | Name of the certificate |
| `domainIds` | array | Yes | List of domain IDs to associate with the certificate |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/dv-certificates",
    method="POST",
    body={"domainIds": [0]},
)
```

## Response

**Success:**
```json
{
  "id": 0,
  "sslCertificateType": "string",
  "programId": 0,
  "serialNumber": "string",
  "name": "string",
  "certificate": "string",
  "issuer": "string",
  "expireAt": 0,
  "privateKeyPath": "string",
  "commonName": "string",
  "commonNameRegex": "string",
  "subjectAlternativeNames": [
    "string"
  ],
  "subjectAlternativeNamesRegex": [
    "string"
  ],
  "chain": "string",
  "createdAt": 0,
  "updatedAt": 0,
  "deletedAt": 0,
  "externalId": 0,
  "sslCertificateStatus": "string"
}
```
