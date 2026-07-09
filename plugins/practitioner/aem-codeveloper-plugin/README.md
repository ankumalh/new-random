# aem-codeveloper-plugin

End-to-end AEM coding plugin for AEM Maven projects. Fetches the project (from Cloud Manager or a local path), then — based on the user's intent — either removes deprecated Java imports / Maven dependencies / OSGi configurations OR migrates the project from Java 8/11 to Java 21 (LTS). Applies automated transformations and AI-assisted build fixes, then either saves the diff as a patch or pushes a new branch on approval.

## Architecture

Six skills. The pipeline is always `fetch → transform → save patch → optional push → cleanup`; the `transform` step dispatches to exactly one specialist (never both) based on the user's request:

| Skill | Role |
|---|---|
| `aem-codeveloper-plugin` | User-facing orchestrator. Gathers intent + coordinates, dispatches specialists, presents results. |
| `aem-code-fetcher` | Specialist. Creates a temporary PAT and shallow-clones a Cloud Manager repository branch into `/workspace/.repo`. |
| `aem-deprecated-api-remover` | Transformation specialist. Selected when the user asks to remove deprecated APIs / dependencies / OSGi configs. Scans, transforms, AI-fixes, and returns a structured coding plugin report. |
| `aem-lts-transpiler` | Transformation specialist. Selected when the user asks to migrate to Java 21 / LTS. Runs OpenRewrite Java and Mockito recipes, POM manipulation scripts, and AI-assisted build fixes; returns a structured migration report. |
| `aem-codeveloper-fix-applier` | Specialist. Two modes — save the working-tree diff to `/workspace/proposed_fix.patch` (Mode 1) or commit + push a new branch (Mode 2). |
| `aem-credentials-cleanup` | Specialist. Revokes the temporary PAT and scrubs `/workspace/git_credentials.json`. |

All specialists have `context: fork` — they run in isolated contexts so credentials and long-running work never enter the orchestrator's transcript. See the orchestrator skill's `SKILL.md` for the full phase sequence.

### Intent routing

The orchestrator decides at Phase 1 which transformation specialist to invoke:

| User intent | Specialist |
|---|---|
| "remove deprecated APIs", "update my code", "fix deprecated imports", "AEM as a Cloud Service compliance" | `aem-deprecated-api-remover` |
| "migrate to Java 21", "migrate to LTS", "AEM 6.5 LTS Java upgrade" | `aem-lts-transpiler` |

If the request is ambiguous the orchestrator asks the user which flow they want; the two specialists never run in the same session.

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

Two transformation flows, both anchored on AEM Maven projects:

- **Deprecated API removal** (`aem-deprecated-api-remover`) — deprecated Java imports, deprecated Maven dependencies, and unmodifiable OSGi configurations. Rules live under `skills/aem-deprecated-api-remover/configs/`. See that skill's `SKILL.md` and `reference/deprecation-reference.md` for the current rule set.
- **Java 21 (LTS) migration** (`aem-lts-transpiler`) — OpenRewrite Java 8/11 → 21 recipe, POM manipulation scripts (compiler config, SCR removal, `apis` classifier, FileVault groupId), `.cloudmanager/java-version` bump, OpenRewrite Mockito 1 → 5 recipe, AI-assisted build fixes. Recipes and scripts live under `skills/aem-lts-transpiler/recipes/` and `skills/aem-lts-transpiler/scripts/`. See that skill's `SKILL.md` and `workflows/full-migration.md` for the 9-step flow.

The pipeline runs one transformation per invocation — never both. `javax` → `jakarta` migrations are explicitly out of scope: AEM 6.5 LTS ships the `javax` namespace via `uber-jar`.
