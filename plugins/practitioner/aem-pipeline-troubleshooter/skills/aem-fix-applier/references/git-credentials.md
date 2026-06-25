# Git Credentials Reference

The fixer reuses credentials that the diagnostician already created. This file documents the schema, the lifecycle, and incident-response steps.

## Credentials file schema

`/workspace/git_credentials.json` is written by the diagnostician in Phase 2 and contains:

```json
{
  "git_url": "https://<displayName>:<token>@git.cloudmanager.adobe.com/<org>/<repo>",
  "branch": "<branch name>",
  "commit": "<commit SHA or empty string>",
  "repository_url": "https://git.cloudmanager.adobe.com/<org>/<repo>",
  "repository_id": "<numeric ID>",
  "pat_prefix": "<UUID generated when creating the PAT>",
  "tenant_id": "<tenant ID>"
}
```

| Field | Sensitivity | Use |
|---|---|---|
| `git_url` | **secret** | clone/push remote — pass to git as the URL argument |
| `repository_url` | not secret | safe to print or include in reports |
| `branch` | not secret | branch to clone / push from |
| `commit` | not secret | specific failing commit (empty = use branch HEAD) |
| `repository_id` | not secret | reference for reports |
| `pat_prefix` | not secret | identifier to revoke the PAT via DELETE |
| `tenant_id` | not secret | needed for the DELETE call |

## Lifecycle

```
1. Diagnostician creates the PAT (POST .../personalAccessTokensWithPrefix?prefix=<uuid> via the cm_pat service)
2. Diagnostician writes the credentials file
3. Diagnostician clones the repo (Mode 1 in your terms — clone is owned by the diagnostician)
4. Fixer Mode 1: Apply reads files and edits — does NOT touch the credentials file
5. Fixer Mode 2: Push reads git_url from the file, pushes via execute_code
6. Fixer Mode 3: Cleanup deletes the PAT (DELETE .../personalAccessTokensWithPrefix?prefix=<uuid> via the cm_pat service)
   and overwrites the credentials file with {}
```

The orchestrator MUST invoke Mode 3 at the end of every flow.

## Rules

1. **Never `read` the credentials file from the orchestrator.** Only the diagnostician (who wrote it) and the fixer (who needs `git_url` and `pat_prefix`) should read it.
2. **Never print the contents of the credentials file.** Print only the non-secret fields when reporting (`pat_prefix`, `branch`, `repository_id`).
3. **Never embed `git_url` in a git command via `bash`.** Use `execute_code` only — the credentialed URL stays inside the Python subprocess invocation.
4. **Mask credentials in any subprocess error output**:
   ```python
   re.sub(r"(https?://)([^:]+):([^@]+)@", r"\1***:***@", stderr)
   ```
5. **Always run Mode 3 cleanup**, even if Mode 1 or Mode 2 fails partway. The PAT exists from the moment Phase 2 of the diagnostician runs — it must be revoked.

## Incident response

If you suspect the credentialed URL or PAT token leaked into a transcript or report:

1. **Run Mode 3 immediately** to revoke the PAT.
2. **Report `failed` from Mode 3 if the revocation fails** — the orchestrator will warn the user.
3. **Do not retry the operation that leaked** — that would re-leak the secret.
4. **Inform the orchestrator** so it can include guidance to the user (manual revocation in Developer Console, plus mention the `pat_prefix` so they can find it).

## Push failure modes

| Symptom | Likely cause | Action |
|---|---|---|
| `remote: Permission to <repo> denied` | PAT lacks push scope | Report; do not retry |
| `error: failed to push some refs` | Branch already exists or non-fast-forward | Append random suffix to branch name; retry once |
| `fatal: unable to access ...: Could not resolve host` | Sandbox network restricted | Report "sandbox network may be disabled" |
| `fatal: HTTP 401` | PAT expired or revoked | Report; do not retry |

In all cases, mask credentials in any error text before printing, and proceed to Mode 3 cleanup.
