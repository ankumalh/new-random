# Autoresearch Run History

## 2026-06-05 19:55:13 IST

- Score: 36.5% (84 passed / 146 failed / 230 total).
- New best across recorded runs: yes (first recorded benchmark run).
- Changed files considered for commit: none; generated `eval_results.json`, `failed_tests.json`, and local `run_history.md` only.
- Local commit: none; baseline run only, no score-improving skill/reference edits.
- Notes: Docker cleanup initially returned `Error response from daemon: 404 page not found`; verified two `aep-api-sandbox:local` containers remained, removed them directly with `docker rm -f`, and verified no matching containers remained before continuing.

## 2026-06-08 14:42:08 IST

- Score: 23.8% (38 passed / 122 failed / 160 total).
- New best across recorded runs: no (best remains 36.5% from 2026-06-05 19:55:13 IST).
- Changed files considered for commit: `plugins/practitioner/discovery/skills/discovery/SKILL.md`, `plugins/practitioner/discovery/skills/discovery/references/assets.md`, `plugins/practitioner/discovery/skills/discovery/references/retry_strategies.md`, `plugins/practitioner/discovery/evals/autoresearch/contested_tests.md`; generated `eval_results.json` and `failed_tests.json` refreshed by the eval.
- Local commit: none; score did not improve beyond the recorded best.
- Notes: Current dirty state existed before this run. Required Docker cleanup command completed successfully after the benchmark.

## 2026-06-08 15:30:40 IST

- Score: n/a (benchmark exited before running cases).
- New best across recorded runs: no (best remains 36.5% from 2026-06-05 19:55:13 IST).
- Changed files considered for commit: none; generated `failed_tests.json` was refreshed by the failed eval startup.
- Local commit: none; environment issue before case execution.
- Notes: Eval startup failed while minting IMS token because Python's default TLS trust store could not verify the IMS host certificate. Required Docker cleanup command completed successfully after the failed benchmark invocation.

## 2026-06-08 15:54:18 IST

- Score: 41.7% (68 passed / 95 failed / 163 total).
- New best across recorded runs: yes (previous best was 36.5% from 2026-06-05 19:55:13 IST).
- Changed files considered for commit: `plugins/practitioner/discovery/skills/discovery/SKILL.md`, `plugins/practitioner/discovery/skills/discovery/references/assets.md`, `plugins/practitioner/discovery/skills/discovery/references/retry_strategies.md`, `plugins/practitioner/discovery/evals/autoresearch/contested_tests.md`; generated `eval_results.json` and `failed_tests.json` refreshed by the eval.
- Local commit: pending analysis and audit.
- Notes: Eval command required `SSL_CERT_FILE=/etc/ssl/cert.pem` to satisfy local Python TLS verification for IMS token minting. Required Docker cleanup command completed successfully after the benchmark invocation.

## 2026-06-08 16:45:43 IST

- Score: 50.9% (83 passed / 80 failed / 163 total).
- New best across recorded runs: yes (previous best was 41.7% from 2026-06-08 15:54:18 IST).
- Changed files considered for commit: `plugins/practitioner/discovery/skills/discovery/SKILL.md`, `plugins/practitioner/discovery/skills/discovery/references/assets.md`, `plugins/practitioner/discovery/skills/discovery/references/retry_strategies.md`, `plugins/practitioner/discovery/evals/autoresearch/contested_tests.md`; generated `eval_results.json` and `failed_tests.json` refreshed by the eval.
- Local commit: `b1d7ba4` (`discovery: improve asset eval score to 50.9%`).
- Notes: Fresh multi-port run used `SSL_CERT_FILE=/etc/ssl/cert.pem` with AO on ports 8080 and 8088. Required Docker cleanup command completed successfully after the benchmark invocation. Pre-existing staged eval/harness/corpus changes remain ignored for autoresearch commit consideration. Pre-commit audit confirmed only allowed files were committed and `run_history.md` was not staged.

## 2026-06-08 19:37:09 IST

- Score: 53.4% (87 passed / 76 failed / 163 total).
- New best across recorded runs: yes (previous best was 50.9% from 2026-06-08 16:45:43 IST).
- Changed files considered for commit: `plugins/practitioner/discovery/skills/discovery/SKILL.md`, `plugins/practitioner/discovery/skills/discovery/references/assets.md`, `plugins/practitioner/discovery/skills/discovery/references/retry_strategies.md`; generated `eval_results.json` and `failed_tests.json` refreshed by the eval.
- Local commit: `04a100a` (`discovery: improve asset eval score to 53.4%`).
- Notes: Fresh multi-port run used `SSL_CERT_FILE=/etc/ssl/cert.pem` with AO on ports 8080 and 8088. Required Docker cleanup command completed successfully after the benchmark invocation. Pre-existing staged eval/harness/corpus changes remain ignored for autoresearch commit consideration. `contested_tests.md` has unrelated documentation churn from this iteration and is excluded from the score-improving runtime commit.

## 2026-06-08 20:37:48 IST

- Score: 54.6% (89 passed / 74 failed / 163 total).
- New best across recorded runs: yes (previous best was 53.4% from 2026-06-08 19:37:09 IST).
- Changed files considered for commit: `plugins/practitioner/discovery/skills/discovery/SKILL.md`, `plugins/practitioner/discovery/skills/discovery/references/assets.md`, `plugins/practitioner/discovery/skills/discovery/references/retry_strategies.md`; generated `eval_results.json` and `failed_tests.json` refreshed by the eval.
- Local commit: `b1eced2` (`discovery: improve asset eval score to 54.6%`).
- Notes: Fresh multi-port run used `SSL_CERT_FILE=/etc/ssl/cert.pem` with AO on ports 8080 and 8088. Required Docker cleanup command completed successfully after the benchmark invocation and removed one `aep-api-sandbox:local` container. The run followed the updated `multi_port_ao_eval.md` isolated-home symlink layout and current subagent instructions will require explorers to read `subagent_prompt.md`.

## 2026-06-08 21:10:06 IST

- Score: 60.7% (99 passed / 64 failed / 163 total).
- New best across recorded runs: yes (previous best was 54.6% from 2026-06-08 20:37:48 IST).
- Changed files considered for commit: `plugins/practitioner/discovery/skills/discovery/SKILL.md`, `plugins/practitioner/discovery/skills/discovery/references/assets.md`, `plugins/practitioner/discovery/evals/autoresearch/contested_tests.md`; generated `eval_results.json` and `failed_tests.json` refreshed by the eval.
- Local commit: `7a3c47f` (`discovery: improve asset eval score to 60.7%`).
- Notes: Fresh multi-port run used `SSL_CERT_FILE=/etc/ssl/cert.pem` with AO on ports 8080 and 8088. Required Docker cleanup command completed successfully after the benchmark invocation, the heartbeat automation was deleted after exit, and both AO servers were stopped cleanly. Score exceeded the 60% stopping threshold.

## 2026-06-10 18:20:00 IST

- Score: 64.0% (48 passed / 27 failed / 75 total).
- New best across recorded runs: n/a — corpus changed from 163 tests to 75 tests; not directly comparable to prior runs.
- Changed files considered for commit: none; score-only run, no skill/reference edits.
- Local commit: none; score-only baseline run on new 75-test corpus.
- Notes: Fresh multi-port run used `SSL_CERT_FILE=/etc/ssl/cert.pem` with AO on ports 8080 and 8088. Docker cleanup removed 1 container. Corpus is now 75 tests (previously 163). AO servers stopped cleanly after run.

## 2026-06-10 23:55:28 IST

- Score: 64.0% (48 passed / 27 failed / 75 total).
- New best across recorded runs: no — ties the prior best 64.0% from 2026-06-10 18:20:00 IST on the same 75-test corpus.
- Changed files considered for commit: none yet; score-only run after stale-plugin cleanup and fresh multi-port restart (discovery reinstalled at content hash ee437fa27c).
- Local commit: none.
- Notes: Fresh multi-port run used `SSL_CERT_FILE=/etc/ssl/cert.pem` with AO on ports 8080 and 8088. Stale `discovery@aem-aia-extensions-local` cache and the user-override marketplace entry were removed before this run, so both servers served the current skill content. Docker cleanup found no leftover `aep-api-sandbox:local` containers (eval removed its own per-episode sandboxes). Live output was streamed to /tmp/eval-run-live.log.
