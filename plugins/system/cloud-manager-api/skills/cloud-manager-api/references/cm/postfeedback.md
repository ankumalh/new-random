---
service: cm
tag: Programs
method: POST
path: api/program/{programId}/feedbacks
operation_id: postFeedback
---

# Post feedback

Add new feedback

## Request

**Method:** `POST`
**Path:** `api/program/{programId}/feedbacks`

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | string | Yes | — | Identifier of the program |

## Request Body

```json
{
  "createdAt": "string",
  "id": 0,
  "rating": 0,
  "comment": "string",
  "type": "string",
  "options": {}
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `createdAt` | string | No | Created time |
| `id` | integer | No | Identifier of the feedback. Unique within the space. |
| `rating` | integer | Yes | Rating values from 1 to 5 |
| `comment` | string | No | Feedback comment |
| `type` | string | Yes | Type of feedback |
| `options` | object | No | Optional information about the feedback |

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/feedbacks",
    method="POST",
    body={"rating": 0, "type": "string"},
)
```
