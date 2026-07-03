# aem-code-modernizer

End-to-end modernization for AEM Maven projects. Fetches the project (from Cloud Manager or a local path), scans for deprecated Java imports, Maven dependencies, and OSGi configurations, applies automated transformations and AI-assisted build fixes, and either saves the diff as a patch or pushes a new branch on approval.

## Architecture

Five skills:

| Skill | Role |
|---|---|
| `aem-code-modernizer` | User-facing orchestrator. Drives the workflow, gathers inputs, dispatches specialists, presents results. |
| `aem-code-fetcher` | Specialist. Creates a temporary PAT and shallow-clones a Cloud Manager repository branch into `/workspace/.repo`. |
| `aem-deprecated-api-remover` | Specialist. Scans, transforms, AI-fixes, and returns a structured modernization report. |
| `aem-fix-applier` | Specialist. Two modes — save the working-tree diff to `/workspace/proposed_fix.patch` (Mode 1) or commit + push a new branch (Mode 2). |
| `aem-credentials-cleanup` | Specialist. Revokes the temporary PAT and scrubs `/workspace/git_credentials.json`. |

All four specialists have `context: fork` — they run in isolated contexts so credentials and long-running work never enter the orchestrator's transcript. See the orchestrator skill's `SKILL.md` for the full phase sequence.

## Dependencies

- **`cloud-manager-api`** (system plugin in this same repo) — provides the Cloud Manager API endpoint reference docs.
- **No external skill dependencies** for reasoning — transformation is self-contained.

## Required Deployment Manifest Configuration

The deployment manifest must define two API configs that this plugin relies on. Add the following under `api_configs`:

```yaml
api_configs:
  cm:
    base_url_env: CM_API_URL              # e.g., https://cloudmanager.adobe.io
    auth_mode: ims
    description: "Adobe Cloud Manager API — programs, pipelines, executions, repository, tenants"
    policy:
      allowed_methods: [GET, POST, PUT, PATCH, DELETE]

  cm_pat:
    base_url_env: CM_API_URL              # same host as cm
    auth_mode: ims
    description: "Cloud Manager tenant-scoped Personal Access Token lifecycle (create/revoke temporary git PAT)."
    policy:
      allowed_methods: [POST, DELETE]
      path_prefix_allowlist:
        - api/tenant
    permission_exempt_paths:
      - api/tenant
```

Notes:

- `cm` requires IMS authentication. The `base_url_env` must be in the platform's SSRF allowlist. It handles all read/write CM API traffic **except** PAT lifecycle.
- `cm_pat` is dedicated to the temporary git PAT lifecycle (`POST`/`DELETE` on `api/tenant/...`). It is the only config with `permission_exempt_paths` so that PAT create/revoke do not trigger a per-call permission prompt during an automated flow. It shares the `cm` host but is deliberately scoped to `POST`/`DELETE` under `api/tenant` so the exemption cannot be reused for any other endpoint. The `api/tenants` read used to resolve the tenant ID stays on `cm` (it is a `GET`).

### Required environment variables

| Variable | Used by | Value |
|---|---|---|
| `CM_API_URL` | `cm` api_config | Base URL for Cloud Manager (`https://cloudmanager.adobe.io`) |

IMS authentication variables (`IMS_*`, `AEM_IMS_*`, etc.) follow your platform's standard IMS configuration; this plugin does not introduce new IMS env vars.

### PAT scope

The fetcher creates a temporary tenant-scoped PAT via `POST /api/tenant/{tenantId}/personalAccessTokensWithPrefix` and the cleanup skill revokes it via `DELETE` on the same path. Both calls go through the dedicated `cm_pat` config (not `cm`). The technical account whose IMS token is used must have permission to create and revoke PATs on the target tenant. This is typically granted via the Cloud Manager Developer Console role assignment.

## Security Notes

- The temporary PAT and the credentialed git URL never appear in the orchestrator's transcript. They are written by the fetcher to `/workspace/git_credentials.json` inside an `execute_code` block, read by downstream specialists in their own subagent contexts, and revoked by `aem-credentials-cleanup` at the end of every Cloud Manager flow.
- The orchestrator MUST invoke `aem-credentials-cleanup` on every terminal path (success, decline, error) whenever the code was fetched from Cloud Manager. Local-path runs skip cleanup.

## Scope

The modernizer handles deprecated Java imports, deprecated Maven dependencies, and unmodifiable OSGi configurations. Rules live under `skills/aem-deprecated-api-remover/configs/`. See that skill's `SKILL.md` and `reference/deprecation-reference.md` for the current rule set.
