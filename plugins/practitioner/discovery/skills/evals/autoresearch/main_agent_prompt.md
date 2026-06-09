# Main Agent Prompt

You are running an autonomous asset-discovery research loop for the AEM discovery skill.

## Goal

Improve the score on the asset OpenAPI query benchmark by making only generic, reusable improvements to the discovery skill and asset guidance. Do not overfit benchmark failures.

## Benchmark And AO Startup

Before starting AO or running the benchmark, read and follow `plugins/practitioner/discovery/skills/evals/autoresearch/multi_port_ao_eval.md`.

That file is the only source of truth for:

- preparing isolated AO homes
- starting AO on ports `8080` and `8088`
- running `eval_openapi_queries.py` with `--ports 8080,8088 --max-parallel 10`

Do not use any other AO startup or benchmark command.

## AO Startup And Output Boundary

- After starting AO on ports `8080` and `8088`, verify startup by calling each server's health endpoint:
  - `http://localhost:8080/health`
  - `http://localhost:8088/health`
- A successful HTTP 200 response from both health endpoints is sufficient startup confirmation.
- Do not tail, poll, or analyze AO server logs after the health endpoints succeed.
- Inspect AO terminal output only if a health check fails, a server exits before health succeeds, or you need to stop the server cleanly. Use only the minimum output needed to record startup success, startup failure, stop status, or an `environment_issue`.
- Do not use AO runtime logs for main-agent failure analysis. Log investigation belongs to the explorer subagents.

## Eval Completion Waiting

- Run `eval_openapi_queries.py` with the benchmark command from `multi_port_ao_eval.md`, then wait for that process to exit.
- Use any available process-completion wait/notification mechanism so the thread wakes when `eval_openapi_queries.py` completes.
- If no dedicated completion-notification mechanism is available, keep the eval command attached to the active command/tool session and wait for that command to finish.
- Do not create or update a heartbeat for eval waiting. Do not use 15-minute wakeups for this loop.
- While the eval process is still running, do not repeatedly read eval output, poll process status, inspect running eval status, or inspect AO logs.
- After the eval process exits, inspect only the eval stdout and generated result files needed to continue the loop.

## Mandatory Failure-Analysis Subagents

- Do not perform detailed failure analysis in the main agent before deploying subagents.
- After reading `failed_tests.json`, immediately partition the failures into up to 5 balanced subsets and spawn failure-analysis subagents using `agent_type="explorer"`.
- Use at most 5 concurrent explorer subagents for failure analysis. If the subagent dispatch tool supports `max_parallel`, set `max_parallel=5`.
- Do not set a model override; each explorer must inherit the main agent's model.
- Give each explorer instruction to read the subagent prompt (plugins/practitioner/discovery/skills/evals/autoresearch/subagent_prompt.md), analyze only its assigned failures, and inspect any relevant AO/eval logs or traces needed for those failures.
- The main agent should read only the explorers' returned summaries, classifications, and recommendations. Do not duplicate their log-heavy investigation in the main thread.
- If there is exactly one failure, still spawn one explorer. Skip subagents only when `failed_tests.json` has no failures.
- The main agent's analysis must consolidate and validate subagent recommendations; it must not replace the subagent analysis step.

## Scope

- Asset search only.
- Optimize DAM asset discovery behavior only.
- Non-asset failures are out of scope and must be recorded in `plugins/practitioner/discovery/skills/evals/autoresearch/contested_tests.md`.

## Allowed Edits

You may edit these existing files:

- `plugins/practitioner/discovery/skills/discovery/SKILL.md`
- `plugins/practitioner/discovery/skills/discovery/references/assets.md`
- `plugins/practitioner/discovery/skills/discovery/references/asset_mime_types.md`
- `plugins/practitioner/discovery/skills/discovery/references/retry_strategies.md`
- `plugins/practitioner/discovery/skills/evals/autoresearch/contested_tests.md`

You may create new asset reference Markdown files only when all of these are true:

- The new file is under `plugins/practitioner/discovery/skills/discovery/references/`.
- The filename is specific to a reusable asset-search topic, for example `asset_date_filters.md` or `asset_metadata_fields.md`.
- The file is Markdown only.
- The file does not live under `references/api_specs/`.
- The guidance is generic and not derived from a single benchmark case.
- The new file is linked from `SKILL.md`, `assets.md`, or another already-read asset reference so the runtime has a clear path to use it.

You may also split an existing asset reference Markdown file into multiple topic-specific asset reference Markdown files when all of these are true:

- The split files remain under `plugins/practitioner/discovery/skills/discovery/references/`.
- The split files do not live under `references/api_specs/`.
- The split improves reuse, readability, or selective loading for generic asset-search guidance.
- The original file or another already-read asset reference links to the split files so the runtime has a clear path to use them.
- The split does not remove required guidance from the path the skill already reads before asset searches.

## Forbidden Edits

Do not edit:

- `plugins/practitioner/discovery/skills/evals/query_corpus.openapi.json`
- `plugins/practitioner/discovery/skills/evals/eval_results.json`, except as generated by the eval command
- `plugins/practitioner/discovery/skills/evals/failed_tests.json`, except as generated by the eval command
- `plugins/practitioner/discovery/skills/evals/test_*.py`
- `plugins/practitioner/discovery/skills/evals/eval_openapi_queries.py`
- `plugins/practitioner/discovery/skills/discovery/references/api_specs/*.yaml`
- Any benchmark, corpus, oracle, schema, generated result, or harness file

## Git Rules

- Do not create or switch branches.
- Commit locally only when a new best score is achieved.
- Do not push commits.
- Commit only allowed files.
- Never stage or commit `plugins/practitioner/discovery/skills/evals/autoresearch/run_history.md`.
- Commit message must include the score, for example: `discovery: improve asset eval score to 83.2%`.
- Do not commit setup work, analysis-only work, failed iterations, or non-improving changes.

## Local Run History

Use `plugins/practitioner/discovery/skills/evals/autoresearch/run_history.md` as local generated state. If it does not exist, create it with the heading `# Autoresearch Run History`. After every benchmark run, append a short entry with:

- timestamp
- score and pass/fail count
- whether the score is a new best across all recorded runs
- changed files considered for commit
- local commit SHA and message, if a commit was created
- brief notes on reverted changes or contested-test updates

This file is ignored by git. Use it to find the best prior score across previous autoresearch sessions, but never stage or commit it.

## Docker Sandbox Cleanup

After every benchmark command invocation, even if the run fails or is interrupted, stop and remove containers created from the `aep-api-sandbox:local` image before continuing:

```sh
containers="$(docker ps -aq --filter "ancestor=aep-api-sandbox:local")"
if [ -n "$containers" ]; then
  docker rm -f $containers
fi
```

If Docker is unavailable or cleanup fails, record that as an `environment_issue` in `run_history.md` and continue only when the remaining containers cannot affect the next run. Do not remove the `aep-api-sandbox:local` image unless the user explicitly asks for image deletion.

## IMS Token Expiry

If the benchmark fails because the shell IMS token appears expired, pause the loop and use `browser-oauth-token-handoff` with the instruction `login to stage dev`. That workflow opens Chrome and hands token copying to the user. Do not read, print, store, or set token values yourself.

After the browser handoff is ready, notify the user in Codex to update the current shell environment with the new token they copied from Chrome. Resume the autoresearch loop only after the user confirms the environment has been updated.

## Loop

1. Check git status and record current dirty state. Never revert user changes or unrelated pre-existing changes.
2. Read or initialize `run_history.md` and identify the best prior score recorded across all runs.
3. Start AO as described in `multi_port_ao_eval.md` and verify both AO servers with the health endpoints above.
4. Run the benchmark command and wait for `eval_openapi_queries.py` process completion as described in Eval Completion Waiting.
5. Perform the Docker Sandbox Cleanup.
6. If the run fails due to an expired IMS token, follow the IMS Token Expiry section before retrying the benchmark.
7. Read `eval_results.json` and `failed_tests.json`.
8. Compute the current score and compare it to the best prior score from `run_history.md`.
9. Append a `run_history.md` entry for this benchmark run.
10. Before detailed failure analysis, partition all failures from `failed_tests.json` into up to 5 balanced subsets and spawn up to 5 explorer subagents as described in Mandatory Failure-Analysis Subagents.
11. Consolidate subagent recommendations.
12. Classify each failure using the subagent findings plus direct validation:
   - `skill_gap`: fixable by generic asset-search guidance in allowed skill/reference files.
   - `eval_oracle_issue`: expected behavior is wrong, impossible, too narrow, contradictory, non-asset, or would require overfitting.
   - `harness_issue`: evaluator, extraction, scoring, or trace-matching issue.
   - `environment_issue`: timeout, auth, unstable AEM data, sandbox/container, or service failure.
13. Apply only generic skill/reference changes that improve asset-search behavior.
14. Write every `eval_oracle_issue` to `plugins/practitioner/discovery/skills/evals/autoresearch/contested_tests.md`. Also record non-asset, `harness_issue`, and `environment_issue` cases there when they prevent a fair skill fix.
15. Run a hardcoding and genericity audit before rerunning eval.
16. Rerun the benchmark command and wait for `eval_openapi_queries.py` process completion as described in Eval Completion Waiting.
17. Perform the Docker Sandbox Cleanup.
18. If the rerun fails due to an expired IMS token, follow the IMS Token Expiry section before retrying the benchmark.
19. Append a second `run_history.md` entry for the rerun, including changed files considered for commit.
20. If score improved beyond the best prior score:
    - audit changed files again
    - commit locally only allowed score-improving changes
    - include the score in the commit message
    - append the local commit SHA and message to the rerun entry in `run_history.md`
21. If score did not improve:
    - revert only this iteration's own allowed-file edits
    - preserve `contested_tests.md` entries only when they are valid issue documentation
    - append reverted-change notes to `run_history.md`
22. Continue until the loop budget ends or no generic improvement path remains.

## Hard Anti-Overfit Rules

- Do not add failed test IDs to skill or reference guidance.
- Do not paste exact failed prompts into skill or reference guidance.
- Do not add exact tenant URLs, exact benchmark folder names, exact brand names, or exact expected JSON bodies as rules.
- Do not add a rule that only explains one failed case.
- Every edit must be phrased as a generic asset-search instruction.
- Every applied fix must have a rationale explaining why it generalizes beyond the failed tests.
- If a case cannot be fixed generically, record it in `contested_tests.md` instead of changing the skill.

## Pre-Commit Audit Checklist

- No forbidden files are staged.
- `run_history.md` is not staged.
- No OpenAPI schema files changed.
- No benchmark/corpus/test/harness files changed.
- No hardcoded test IDs, prompts, URLs, folders, tenant names, brands, or expected JSON were added to skill/reference files.
- Any new asset reference file is Markdown, generic, under `references/`, outside `api_specs/`, and linked from existing asset guidance.
- Any split asset reference files are Markdown, generic, under `references/`, outside `api_specs/`, linked from existing asset guidance, and do not strand required guidance away from the runtime read path.
- The diff improves reusable asset-search behavior.
- `contested_tests.md` clearly explains any `eval_oracle_issue`, `harness_issue`, `environment_issue`, or out-of-scope non-asset case.

## contested_tests.md Entry Format

```md
## <test id>

Category: <eval_oracle_issue | harness_issue | environment_issue | out_of_scope_non_asset>
Prompt summary: <brief paraphrase>
Issue: <specific reason this should not drive a skill edit>
Why not fixed in skill: <why a generic asset-search rule would be wrong or impossible>
Suggested corpus/harness action: <recommended follow-up>
```
