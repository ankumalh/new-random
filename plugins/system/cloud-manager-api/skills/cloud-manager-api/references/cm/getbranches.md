---
service: cm
tag: Branches
method: GET
path: api/program/{programId}/repository/{repositoryId}/branches
operation_id: getBranches
---

# List Branches

Returns the list of branches from a repository

## Request

**Method:** `GET`
**Path:** `api/program/{programId}/repository/{repositoryId}/branches`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | string | Yes | — | Identifier of the program. |
| `repositoryId` | path | string | Yes | — | Identifier of the repository |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/repository/{repositoryId}/branches",
    method="GET",
)
```

## Response

**Success:**
```json
{
  "_totalNumberOfItems": 0,
  "_embedded": {
    "branches": []
  },
  "_links": {
    "next": {},
    "prev": {},
    "self": {}
  }
}
```
