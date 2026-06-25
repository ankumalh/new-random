---
service: cm
tag: Repositories
method: GET
path: api/program/{programId}/repository/{repositoryId}
operation_id: getRepository
---

# Get Repository

Returns an repository by its id

## Request

**Method:** `GET`
**Path:** `api/program/{programId}/repository/{repositoryId}`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | string | Yes | — | Identifier of the program |
| `repositoryId` | path | string | Yes | — | Identifier of the repository |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/repository/{repositoryId}",
    method="GET",
)
```

## Response

**Success:**
```json
{
  "repo": "Adobe-Marketing-Cloud",
  "description": "Description",
  "repositoryUrl": "https://git.cloudmanager.adobe.com/weretailprod/we-retail-global",
  "_links": {
    "http://ns.adobe.com/adobecloud/rel/program": {},
    "http://ns.adobe.com/adobecloud/rel/branches": {},
    "self": {}
  }
}
```
