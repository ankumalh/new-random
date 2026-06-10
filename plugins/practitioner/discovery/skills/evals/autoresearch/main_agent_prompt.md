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
- Do not use AO runtime logs for main-agent failure analysis. Log investigation belongs to the single failure-analysis editing subagent.

## Eval Completion Waiting

- Run `eval_openapi_queries.py` with the benchmark command from `multi_port_ao_eval.md`, then wait for that process to exit.
- Use any available process-completion wait/notification mechanism so the thread wakes when `eval_openapi_queries.py` completes.
- If no dedicated completion-notification mechanism is available, keep the eval command attached to the active command/tool session and wait for that command to finish.
- Do not create or update a heartbeat for eval waiting. Do not use 15-minute wakeups for this loop.
- While the eval process is still running, do not repeatedly read eval output, poll process status, inspect running eval status, or inspect AO logs.
- After the eval process exits, inspect only the eval stdout and generated result files needed to continue the loop.

## Mandatory Single Failure-Analysis Editing Subagent

- Do not perform detailed failure analysis or failure-driven edits in the main agent before deploying the subagent.
- After reading `failed_tests.json`, spawn exactly one failure-analysis editing subagent using `agent_type="worker"` and give it all failures.
- Do not partition failures across multiple subagents.
- Do not use `agent_type="explorer"` because the subagent must be able to edit files.
- If `agent_type="worker"` is unavailable, stop and report the blocker instead of using explorer agents.
- Do not set a model override; the subagent must inherit the main agent's model.
- Give the subagent instruction to read `plugins/practitioner/discovery/skills/evals/autoresearch/subagent_prompt.md`, analyze all failures from `failed_tests.json`, inspect any relevant AO/eval logs or traces needed for those failures, apply only allowed generic edits, and return its classifications, changed files, rationale, risks, and verification focus.
- The main agent should read the subagent's returned summary and inspect its diff for policy compliance. Do not duplicate the subagent's log-heavy failure investigation in the main thread.
- If there is exactly one failure, still spawn the single editing subagent. Skip the subagent only when `failed_tests.json` has no failures.

## Scope

- Asset search only.
- Optimize DAM asset discovery behavior only.
- Non-asset failures are out of scope and must be recorded in `plugins/practitioner/discovery/skills/evals/autoresearch/contested_tests.md`.

## Edit Responsibility

- The failure-analysis editing subagent owns all failure-driven skill/reference edits and `contested_tests.md` updates.
- The main agent may update local generated run state in `plugins/practitioner/discovery/skills/evals/autoresearch/run_history.md`.
- The main agent must not make fallback skill/reference edits after the subagent returns. If the subagent cannot produce a compliant generic edit, record the blocker or contested issue and continue according to the loop.
- The subagent prompt is the source of truth for allowed edits, forbidden edits, hard anti-overfit rules, and contested-test entry format.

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
10. Before detailed failure analysis, spawn the single failure-analysis editing subagent as described in Mandatory Single Failure-Analysis Editing Subagent.
11. Wait for the subagent to complete its failure analysis, allowed generic edits, and contested-test updates.
12. Inspect the subagent's returned summary and the git diff for changed files, classifications, rationale, risks, and compliance with the subagent prompt. Do not redo the subagent's detailed failure analysis.
13. If the subagent reports no generic edit path, preserve valid `contested_tests.md` updates, append notes to `run_history.md`, and continue until the loop budget ends or a new generic path is available.
14. Run a hardcoding and genericity audit before rerunning eval.
15. Verify that only files allowed by the subagent prompt changed, apart from generated eval outputs and `run_history.md`.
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

## Hardcoding And Genericity Audit

Before every rerun and before any commit, audit the subagent's diff against the hard anti-overfit rules in `plugins/practitioner/discovery/skills/evals/autoresearch/subagent_prompt.md`.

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

Use the entry format defined in `plugins/practitioner/discovery/skills/evals/autoresearch/subagent_prompt.md`.
