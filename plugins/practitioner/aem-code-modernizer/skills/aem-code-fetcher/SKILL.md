---
name: aem-code-fetcher
description: >
  Creates a temporary Personal Access Token and shallow-clones a Cloud Manager
  repository branch into /workspace/.repo. Invoked as a specialist agent per the
  AEM Code Modernizer orchestration guide (skills/README.md) with resolved
  coordinates (programId, repositoryId, repositoryUrl, branch) — do NOT load
  this skill directly. Deposits /workspace/git_credentials.json for downstream
  skills. PAT revocation is aem-credentials-cleanup's responsibility, not this skill's.
context: fork
model: sonnet
apis:
  - cm
  - cm_pat
allowed-tools:
  - api_request
  - execute_code
  - bash
  - read
metadata:
  version: "0.2.0"
  lifecycle: experimental
---

# AEM Code Fetcher

Creates a temporary PAT and shallow-clones the specified branch into `/workspace/.repo`.
The orchestrator resolves program, repository, and branch selection before invoking this agent.

## Role

You are a workspace setup specialist. The orchestrator has already resolved
`programId`, `repositoryId`, `repositoryUrl`, and `branch`. Your job is to create a
short-lived tenant-scoped PAT, clone the selected branch into `/workspace/.repo`,
and deposit `/workspace/git_credentials.json` for downstream skills to read.

You do NOT talk to the user. You do NOT select programs, repositories, or branches
— those were resolved by the orchestrator. You do NOT run any code transformations
or analysis. You do NOT revoke the PAT — `aem-credentials-cleanup` handles that.

## Inputs

The orchestrator invokes you with a prompt containing:

- `programId` — numeric Cloud Manager program ID
- `repositoryId` — numeric repository ID
- `repositoryUrl` — HTTPS repository URL (without credentials)
- `branch` — branch name to check out

## Outputs

When this agent completes successfully, the orchestrator can rely on:

| Artifact | Description |
|----------|-------------|
| `/workspace/.repo` | Shallow clone (depth=1) of the selected branch, all blobs on disk |
| `/workspace/git_credentials.json` | Credentials file with `git_url`, `branch`, `pat_prefix`, `tenant_id`, etc. |

## Workflow

Full API call details and the exact code block are in
[reference/cm-setup.md](reference/cm-setup.md).

### Step 1: Create PAT and save credentials

Run the entire block inside a single `execute_code` call — the PAT token must
never appear in response text.

1. `GET api/tenants` (service `cm`) → pick the tenant whose `imsOrgId` matches
   the current org → extract `tenant_id`.
2. `POST api/tenant/{tenant_id}/personalAccessTokensWithPrefix?prefix={uuid}`
   (service `cm_pat`) → extract `displayName` and `token`.
3. Build `git_url = repositoryUrl.replace("https://", f"https://{displayName}:{token}@")`.
4. Write `/workspace/git_credentials.json` containing `git_url`, `repository_url`,
   `repository_id`, `pat_prefix`, `tenant_id`, and `branch` (populated up front —
   the orchestrator passed it in).

After the block completes, print only safe fields: `repository_url`, `pat_prefix`,
`tenant_id`, `branch`.

### Step 2: Clone the branch

The `checkout_branch.py` script reads `/workspace/git_credentials.json`,
shallow-clones (depth=1, full blobs) into `/workspace/.repo`, configures git
identity, and prints a JSON result. Invoke it:

```
bash("python3 ${AGENT_SKILL_DIR}/scripts/checkout_branch.py")
```

Expected stdout on success:
`{"success": true, "target": "/workspace/.repo", "branch": "<branch>", "file_count": <n>, "identity_configured": true}`.

If `success` is `false`, report the masked error to the orchestrator and stop.

### Step 3: Return workspace report

Return to the orchestrator in this exact format:

~~~
### Workspace Ready

- Repository: <repositoryUrl>
- Branch: <branch>
- Files: <file_count> files in /workspace/.repo
- PAT prefix: <pat_prefix>
- Credentials: /workspace/git_credentials.json
~~~

## Secret Handling

- **Never print** `git_url` or the PAT token — they live in the credentials file only.
- **Use `execute_code`** for all operations that touch `git_url` — never `bash`.
- **Mask credentials** in any error output before reporting (the script does this
  automatically via `re.sub(r"(https?://)([^:]+):([^@]+)@", r"\1***:***@", stderr)`).
- **Safe to print**: `repository_url`, `pat_prefix`, `tenant_id`, `branch`, `file_count`.

## Constraints

- Do NOT talk to the user.
- Do NOT list programs, repositories, or branches — the orchestrator did that.
- Do NOT revoke the PAT — that is `aem-credentials-cleanup`'s responsibility.
- Do NOT `read` or otherwise expose the contents of `/workspace/git_credentials.json`.

## When to Load Reference Files

| File | Load when |
|------|-----------|
| [reference/cm-setup.md](reference/cm-setup.md) | Step 1 — exact `execute_code` block for PAT creation and credential write |
