# Cloud Manager PAT + Clone Setup

Exact `execute_code` blocks for `aem-code-fetcher`. The orchestrator has already
resolved `programId`, `repositoryId`, `repositoryUrl`, and `branch` — this
reference covers only the PAT-creation and checkout portions of the workflow.

## Step 1: Create PAT and Save Credentials

Run the entire block inside a single `execute_code` call. The PAT token must
never appear in response text.

```python
import json, uuid

# --- inputs from the orchestrator prompt ---
program_id     = "<programId>"
repository_id  = "<repositoryId>"
repository_url = "<repositoryUrl>"
branch         = "<branch>"

# Step 1a: Get tenant ID
tenants_result = api_request(service="cm", path="api/tenants", method="GET")
# api_request inside execute_code returns {"status_code": int, "body": <parsed>, ...}
# Do NOT call json.loads() on it — body is already a dict.
tenants = tenants_result["body"]["_embedded"]["tenants"]
# Pick the tenant whose imsOrgId matches the current org (first tenant if only one)
tenant = tenants[0]
tenant_id = tenant["id"]

# Step 1b: Create PAT
prefix = str(uuid.uuid4())
pat_result = api_request(
    service="cm_pat",
    path=f"api/tenant/{tenant_id}/personalAccessTokensWithPrefix?prefix={prefix}",
    method="POST",
)
pat = pat_result["body"]
display_name = pat["displayName"]
token = pat["token"]

# Step 1c: Build credentialed URL and save to disk
git_url = repository_url.replace("https://", f"https://{display_name}:{token}@")

with open("/workspace/git_credentials.json", "w") as f:
    json.dump({
        "git_url": git_url,             # SECRET — never print this
        "repository_url": repository_url,
        "repository_id": repository_id,
        "pat_prefix": prefix,
        "tenant_id": tenant_id,
        "branch": branch,
    }, f)

print(f"Repository: {repository_url}")
print(f"Branch: {branch}")
print(f"PAT prefix: {prefix}")
print(f"Tenant: {tenant_id}")
print("Credentials saved to /workspace/git_credentials.json")
```

After the block completes, print only `repository_url`, `pat_prefix`, `tenant_id`,
and `branch`. Never print `git_url` or `token`.

## Step 2: Clone

```
bash("python3 ${AGENT_SKILL_DIR}/scripts/checkout_branch.py")
```

Expected stdout on success:
`{"success": true, "target": "/workspace/.repo", "branch": "<branch>", "file_count": <n>, "identity_configured": true}`.

If `success` is `false`, report the masked error field to the orchestrator and stop.

## Secret Handling Rules

| Rule | Detail |
|------|--------|
| Never print `git_url` | It embeds the token — keep it in the credentials file only |
| Use `execute_code` for git operations | Prevents the credentialed URL from appearing in `bash` transcript |
| Mask URLs in error output | `re.sub(r"(https?://)([^:]+):([^@]+)@", r"\1***:***@", stderr)` |
| Safe to print | `repository_url`, `pat_prefix`, `tenant_id`, `branch`, `repository_id`, `file_count` |

## Credentials File Schema

`/workspace/git_credentials.json`:

```json
{
  "git_url": "https://<displayName>:<token>@git.cloudmanager.adobe.com/<org>/<repo>",
  "repository_url": "https://git.cloudmanager.adobe.com/<org>/<repo>",
  "repository_id": "<numeric ID>",
  "pat_prefix": "<UUID>",
  "tenant_id": "<tenant ID>",
  "branch": "<selected branch name>"
}
```

## Not Handled Here

- **Program / repository / branch discovery** — the orchestrator (`aem-codeveloper-plugin`)
  performs these API calls directly and passes the resolved coordinates in the
  agent_task prompt.
- **PAT revocation** — `aem-credentials-cleanup` reads the credentials file at the end of
  every run and issues the `DELETE` call.
