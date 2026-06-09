---
service: cm
tag: ContentSets
method: POST
path: api/program/{programId}/contentFlow/checkCompatibility
operation_id: checkBackflowCompatibility
---

# Backflow Compatibility between source and target environments

Returns the compatibility between source and target environments

## Request

**Method:** `POST`
**Path:** `api/program/{programId}/contentFlow/checkCompatibility`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | string | Yes | — | Identifier of the program |

## Request Body

```json
{
  "sourceEnvironmentId": "string",
  "destinationEnvironmentId": "string",
  "tier": "string"
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `sourceEnvironmentId` | string | Yes |  |
| `destinationEnvironmentId` | string | Yes |  |
| `tier` | string | No |  |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/contentFlow/checkCompatibility",
    method="POST",
    body={"sourceEnvironmentId": "string", "destinationEnvironmentId": "string"},
)
```

## Response

**Success:**
```json
{
  "sourceEnvironmentId": "1234",
  "sourceTopologyId": "1a2b3cd4",
  "destinationEnvironmentId": "5678",
  "destinationTopologyId": "1a2b3cd4",
  "tier": "author",
  "overallResult": "PASS",
  "overallMessage": "Destination Topology cannot be prod.",
  "failedValidation": "TIER_NOT_ALLOWED",
  "responseStatusCode": 0
}
```
