---
service: cm
tag: Programs
method: PATCH
path: api/program/{programId}/newRelicUsers
operation_id: createDeleteNewRelicSubAccountUsers
---

# Create and Delete New Relic Sub Account users

Create and Delete New Relic Sub Account users for this program

## Request

**Method:** `PATCH`
**Path:** `api/program/{programId}/newRelicUsers`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | string | Yes | — | Identifier of the program |

## Request Body

```json
{
  "id": "42",
  "firstName": "John",
  "lastName": "Doe",
  "email": "foobar@newrelic.com",
  "role": "admin",
  "owner": false
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `id` | string | No | Identifier of the New Relic sub account User |
| `firstName` | string | No | First name of the New Relic sub account User |
| `lastName` | string | No | Last name of the New Relic sub account User |
| `email` | string | No | email of the New Relic sub account user |
| `role` | string | No | Role of the New Relic sub account user |
| `owner` | boolean | No | Owner detail of the New Relic sub account User |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/newRelicUsers",
    method="PATCH",
    body={"id": "42", "firstName": "John", "lastName": "Doe"},
)
```

## Response

**Success:**
```json
{
  "_totalNumberOfNewRelicSubAccountUsers": 0,
  "applicationId": "44",
  "_embedded": {
    "newRelicUsers": []
  },
  "_links": {
    "http://ns.adobe.com/adobecloud/rel/application": {},
    "http://ns.adobe.com/adobecloud/rel/newRelicSubAccount": {},
    "self": {}
  }
}
```
