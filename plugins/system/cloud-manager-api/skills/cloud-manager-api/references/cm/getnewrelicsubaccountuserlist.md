---
service: cm
tag: Programs
method: GET
path: api/program/{programId}/newRelicUsers
operation_id: getNewRelicSubAccountUserList
---

# Get New Relic Sub Account users list

Get New Relic Sub Account users list for this program

## Request

**Method:** `GET`
**Path:** `api/program/{programId}/newRelicUsers`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | string | Yes | — | Identifier of the program |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/newRelicUsers",
    method="GET",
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
