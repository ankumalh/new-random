# Asset Discovery Autoresearch

This folder contains prompts and operating notes for the asset-only autoresearch loop that improves the AEM discovery skill against the OpenAPI query benchmark.

## Benchmark Command

```sh
python3 plugins/practitioner/discovery/skills/evals/eval_openapi_queries.py \
  --benchmark plugins/practitioner/discovery/skills/evals/query_corpus.openapi.json \
  --output plugins/practitioner/discovery/skills/evals/eval_results.json \
  --failed-output plugins/practitioner/discovery/skills/evals/failed_tests.json
```

## AO Startup Command

Start AO for autoresearch sessions with a bounded tool-call budget:

```sh
(cd ../ao && AGENT_TOKEN_VALIDATION_ENABLED=false AGENT_MANIFEST=aem-aia AGENT_MAX_TOOL_CALLS=30 make server)
```

`AGENT_MAX_TOOL_CALLS=30` is intentional. It keeps sessions within 30 tool calls, which should cover the expected tool-call budget for most eval cases while forcing bounded loop iterations.

## Files

- `main_agent_prompt.md`: prompt for the main autonomous loop agent.
- `subagent_prompt.md`: prompt for failure-analysis subagents.
- `contested_tests.md`: single report for eval oracle, harness, environment, and out-of-scope cases.
- `run_history.md`: local generated run ledger; ignored by git and never committed.

## Core Rules

- Asset search only.
- Do not edit benchmark, corpus, test, harness, generated result, or OpenAPI schema files.
- Do not create branches.
- Commit locally only when a new best score is achieved, and include the score in the commit message.
- Do not push commits.
- Update `run_history.md` after every benchmark run, but never stage or commit it.
- After every benchmark command invocation, stop and remove containers created from the `aep-api-sandbox:local` image before continuing; do not delete the image unless explicitly requested.
- If the IMS token expires during a long loop, use `browser-oauth-token-handoff` to log in to Stage Dev, then prompt the user in Codex to update the shell environment with the token from Chrome.
- Do not hardcode failed test IDs, exact prompts, tenant URLs, folders, brands, or expected JSON bodies into the skill.
- Every skill/reference change must be generic, reusable asset-search guidance.
- New asset reference files are allowed only as generic Markdown files under `plugins/practitioner/discovery/skills/discovery/references/`, outside `api_specs/`, and must be linked from existing asset guidance.
- Existing asset reference files may be split into multiple generic Markdown reference files when that makes the guidance easier to read, reuse, or load selectively. Preserve clear links from the original or another already-read asset reference.
- Failure-analysis subagents should use `agent_type="explorer"` with no model override, so they inherit the main agent's model.
- If a failure cannot be fixed generically, record it in `contested_tests.md`.
