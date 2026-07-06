# aem-pipeline-troubleshooter

End-to-end troubleshooter for AEM Cloud Manager pipeline failures. Verifies failure from the CM API, downloads step logs, clones the failing commit, diagnoses against logs **and** source, proposes a code fix as a reviewable diff, and pushes to a new branch on approval.

## Architecture

Five skills across three layers:

| Layer | Skill | Role |
|---|---|---|
| Orchestrator | `aem-pipeline-troubleshooter` | User-facing entry point. Resolves coordinates, identifies failed step + pipeline type, visibly routes to the appropriate investigation specialist. After receiving findings, presents diagnosis, handles fix approval, and delegates to the fixer and cleanup. |
| Investigator | `aem-build-troubleshooter` | Fork specialist for `build` step failures. Downloads step logs, invokes the diagnostician, returns structured findings. |
| Investigator | `aem-config-deploy-troubleshooter` | Fork specialist for CONFIG pipeline `deploy` failures. Downloads step logs, scans for CDN/LogForwarding/MaintenanceTasks/API error patterns, reads the troubleshooting guide, invokes the diagnostician with CONFIG context, returns structured findings. |
| Worker | `aem-failure-diagnostician` | Fork worker. Resolves the repo, creates a temporary PAT, clones the failing commit, and produces structured findings by pairing log evidence with cloned source. |
| Worker | `aem-fix-applier` | Fork worker. Three modes — apply edits + generate diff (Mode 1), push approved changes (Mode 2), revoke the PAT and scrub credentials (Mode 3). |

### Dependency chain

```
aem-pipeline-troubleshooter (orchestrator)
├── aem-build-troubleshooter (investigator fork)
│   └── aem-failure-diagnostician (worker fork)
├── aem-config-deploy-troubleshooter (investigator fork)
│   └── aem-failure-diagnostician (worker fork)
└── aem-fix-applier (worker fork — Modes 1, 2, 3)
```

Adding support for a new step type requires only a new investigator skill — the orchestrator's routing table and the worker skills are untouched.

## Dependencies

- **`cloud-manager-api`** (system plugin in this same repo) — provides the Cloud Manager API endpoint reference docs.
- **No external skill dependencies** for reasoning — diagnosis is self-contained.

## Required Deployment Manifest Configuration

The deployment manifest must define three API configs that this plugin relies on. Add the following under `api_configs`:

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

  cm_logs:
    kind: dynamic
    auth_mode: none
    description: "Cloud Manager log download — pass the full Azure Blob Storage URL returned by the CM logs endpoint as the path."
    host_allowlist:
      - core.windows.net
    policy:
      allowed_methods: [GET]
```

Notes:

- `cm` requires IMS authentication. The `base_url_env` must be in the platform's SSRF allowlist. It handles all read/write CM API traffic **except** PAT lifecycle.
- `cm_pat` is dedicated to the temporary git PAT lifecycle (`POST`/`DELETE` on `api/tenant/...`). It is the only config with `permission_exempt_paths` so that PAT create/revoke do not trigger a per-call permission prompt during an automated flow. It shares the `cm` host but is deliberately scoped to `POST`/`DELETE` under `api/tenant` so the exemption cannot be reused for any other endpoint. The `api/tenants` read used to resolve the tenant ID stays on `cm` (it is a `GET`).
- `cm_logs` is a `dynamic`-kind config: the LLM passes the full Azure Blob URL (returned by the CM `getsteplogs` endpoint) as the `path` argument. `auth_mode: none` is correct because Azure pre-signs the URL with a SAS token. The `host_allowlist` restricts which hosts the dynamic URL may target.

### Required environment variables

| Variable | Used by | Value |
|---|---|---|
| `CM_API_URL` | `cm` api_config | Base URL for Cloud Manager (`https://cloudmanager.adobe.io`) |

IMS authentication variables (`IMS_*`, `AEM_IMS_*`, etc.) follow your platform's standard IMS configuration; this plugin does not introduce new IMS env vars.

### PAT scope

The diagnostician creates a temporary tenant-scoped PAT via `POST /api/tenant/{tenantId}/personalAccessTokensWithPrefix` and the fixer revokes it via `DELETE` on the same path. Both calls go through the dedicated `cm_pat` config (not `cm`). The technical account whose IMS token is used must have permission to create and revoke PATs on the target tenant. This is typically granted via the Cloud Manager Developer Console role assignment.

## Security Notes

- The temporary PAT and the credentialed git URL never appear in the orchestrator's transcript. They are written by the diagnostician to `/workspace/git_credentials.json` inside an `execute_code` block, read by the fixer in its own subagent context, and revoked by fixer Mode 3 at the end of every flow.
- The orchestrator MUST invoke fixer Mode 3 even on the no-fix path. See `skills/aem-pipeline-troubleshooter/guidelines/secret-handling.md`.

## Scope

The troubleshooter handles **`build` step failures only** in this revision. It refers all other step types (`codeQuality`, `buildWebTier`, `deploy`, `deployWebTier`, `prodPerformance`, `buildImage`, `validate`) to Adobe Support. See `skills/aem-pipeline-troubleshooter/guidelines/scope-boundaries.md`.
