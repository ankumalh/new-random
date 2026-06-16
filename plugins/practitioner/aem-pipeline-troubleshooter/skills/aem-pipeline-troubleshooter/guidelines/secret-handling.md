# Secret Handling

The pipeline troubleshooter creates and uses a temporary Personal Access Token (PAT) for the Cloud Manager git remote. This document captures the non-negotiable rules around that secret.

## What is the secret

When the diagnostician runs, it:
1. Creates a PAT scoped to the user's tenant via `POST api/tenant/{tenantId}/personalAccessTokensWithPrefix?prefix={prefix}` through the dedicated `cm_pat` service.
2. Receives a `{displayName, token}` payload.
3. Constructs a credentialed git URL of the form `https://{displayName}:{token}@git.cloudmanager.adobe.com/<org>/<repo>`.
4. Writes the credentialed URL (plus tenant_id, pat_prefix, branch, etc.) to `/workspace/git_credentials.json`.

The **token** value and the **credentialed URL** are both secrets. The **pat_prefix** is not a secret — it identifies the PAT for later revocation.

## Rules — orchestrator

1. **Never `read` `/workspace/git_credentials.json`.** You have no reason to. The diagnostician and fixer read it in their own contexts.
2. **Never display the contents of that file.** Not in user-facing messages, not in summaries, not in error reports.
3. **Never embed a credentialed git URL or a PAT token in any output.** If a subagent's report contains one (it shouldn't, but defense in depth), strip it before showing the user.
4. **Invoke fixer Mode 3 (Cleanup) whenever the diagnostician ran.** Cleanup is required on every flow where the diagnostician created a PAT — including no-fix, declined, and error paths. Skip cleanup only when the diagnostician never ran (no failed step, or out-of-scope step type).
5. **If cleanup fails, warn the user.** Tell them to revoke the PAT manually in the Cloud Manager Developer Console. Include the `pat_prefix` so they can find it. Do NOT include the token.

## Rules — diagnostician and fixer (enforced in their SKILL.md)

1. All operations involving the credentialed URL run inside `execute_code` blocks (Python subprocess), never `bash`. This keeps the URL inside the Python execution boundary.
2. Subprocess error output is regex-masked before printing: `re.sub(r"(https?://)([^:]+):([^@]+)@", r"\1***:***@", stderr)`.
3. Report payloads include `pat_prefix` only — never the token, never the credentialed URL.

## If a leak happens

If a credentialed URL or token appears in any output you receive from a subagent:

1. Do **not** include it in the user-facing response.
2. Immediately invoke fixer Mode 3 to revoke the PAT.
3. Inform the user that the PAT has been revoked and that they should rotate any unrelated credentials if they suspect broader exposure.

## Workspace hygiene

- The session sandbox is single-tenant; nothing in `/workspace/` survives across sessions. The credentials file is automatically gone when the session ends.
- That said, **always run cleanup explicitly** within the session — relying on sandbox teardown is not a substitute for revoking the PAT via API.
