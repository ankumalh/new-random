# Asset Discovery Autoresearch

This folder contains prompts and operating notes for the asset-only autoresearch loop that improves the AEM discovery skill against the OpenAPI query benchmark.

## Benchmark Command

```sh
python plugins/practitioner/discovery/skills/evals/eval_openapi_queries.py \
  --benchmark plugins/practitioner/discovery/skills/evals/query_corpus.openapi.json \
  --output plugins/practitioner/discovery/skills/evals/eval_results.json \
  --failed-output plugins/practitioner/discovery/skills/evals/failed_tests.json
```

## Files

- `main_agent_prompt.md`: prompt for the main autonomous loop agent.
- `subagent_prompt.md`: prompt for failure-analysis subagents.
- `contested_tests.md`: single report for eval oracle, harness, environment, and out-of-scope cases.

## Core Rules

- Asset search only.
- Do not edit benchmark, corpus, test, harness, generated result, or OpenAPI schema files.
- Do not create branches.
- Commit only when a new best score is achieved, and include the score in the commit message.
- Do not hardcode failed test IDs, exact prompts, tenant URLs, folders, brands, or expected JSON bodies into the skill.
- Every skill/reference change must be generic, reusable asset-search guidance.
- New asset reference files are allowed only as generic Markdown files under `plugins/practitioner/discovery/skills/discovery/references/`, outside `api_specs/`, and must be linked from existing asset guidance.
- Failure-analysis subagents should use `agent_type="explorer"` with no model override, so they inherit the main agent's model.
- If a failure cannot be fixed generically, record it in `contested_tests.md`.
