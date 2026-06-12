# Replication service — call shape and response parsing

The `experience-replication` skill talks to a single backend service. This file documents the
one call and how to read its response. None of this detail is for the user — keep it internal.

## The single call

| Property | Value |
|----------|-------|
| Service | `replication` (manifest `api_config`; `auth_mode: bearer_only`) |
| Method | `POST` |
| Path | `api/ims/agents?operation=chat_stream_external_v2` |
| Body | `{"agent_name": "External-Replication-Agent", "query": "<standalone question>", "stream": false}` |
| Extra headers | `{"Accept": "text/event-stream"}` |
| Auth | The user's IMS bearer token is injected automatically by `bearer_only`. Do **not** set `Authorization` yourself. |

`agent_name` is constant (`External-Replication-Agent`) — it selects the backend agent. `query` is the
user's question (rewritten to be standalone for follow-ups). `stream: false` asks the gateway for a
single buffered response rather than an incremental stream.

## Reading the response

Even with `stream: false`, the gateway replies with a Server-Sent-Events (SSE) payload in `body`:
lines of the form `data: {json}`, terminated by `data: [DONE]`. The answer to relay is the **first**
`output_text` inside the **first** event whose `event_type` is `message`:

```
event_type == "message"
  → data.output[]                  # array of output items
      item.type == "message"
        → content[]
            content.type == "output_text"
              → content.text        # <-- the answer to relay
```

Items of type `reasoning` and `ping`/`[DONE]` events are ignored. If no `message`/`output_text` is
found, treat it as an empty answer (tell the user nothing was returned).

### Parsing reliably with execute_code

The raw stream is awkward to read by eye. Parse it deterministically — pass the `body` string from
`api_request` into a small script like:

```python
import json

def extract_answer(sse_text: str) -> str:
    for line in sse_text.splitlines():
        line = line.strip()
        if not line.startswith("data:"):
            continue
        payload = line[len("data:"):].strip()
        if payload == "[DONE]":
            continue
        try:
            event = json.loads(payload)
        except json.JSONDecodeError:
            continue
        if event.get("event_type") != "message":
            continue
        for item in event.get("data", {}).get("output", []):
            if item.get("type") != "message":
                continue
            for part in item.get("content", []):
                if part.get("type") == "output_text":
                    return part.get("text", "")
    return ""  # nothing usable -> report no answer
```

## Notes

- The backend scopes all results to the environments the user's token is authorized for; there is no
  client-side filtering and no org/sandbox header is required (`bearer_only`).
- The backend may answer by asking for more scope (a program or environment ID). Detect that in the
  returned text and relay it to the user as a clarification.
- The backend can be slow (interactive LLM agent behind the gateway); expect occasional long latencies.
- Host is wired to the **stage** gateway for now; the production host is a follow-up once confirmed.
