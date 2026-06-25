---
service: cm
tag: Pipelines
method: POST
path: api/program/{programId}/pipelines
operation_id: createPipeline
spec_source: undocumented
---

# Create Pipeline

Creates a Cloud Service (CS) pipeline in a program.

> **Not in the official Cloud Manager swagger spec.** This endpoint is undocumented and was
> derived from the Cloud Manager UI (`addPipeline` POSTs the body to the program's
> `rel/pipelines` HAL href). This file is **hand-authored** — it will NOT be reproduced if the
> reference is regenerated from `api.yaml`. Keep it out of any regenerate-and-overwrite step.
>
> **Bodies below are transcribed from captured live UI POST payloads** (CI_CD, WEB_TIER, CONFIG,
> FRONT_END). Edge/EDS and Coding Agent pipelines are **not covered** pending a verified contract —
> do not construct them from this reference.
>
> **Scope:** Cloud Service programs only. AMS programs and AMS-only fields
> (`managed`/`cse`, dispatcher configs, `loadTest`/`assetsTest` weights, `assetCollectionId`,
> `skipDetachingDispatchers`, PREPROD) are out of scope.

## Request

**Method:** `POST`
**Path:** `api/program/{programId}/pipelines`

The path is the program's `http://ns.adobe.com/adobecloud/rel/pipelines` HAL link — the same
collection used by `GET .../pipelines`. Resolve `programId` from the program resource; do not
hardcode the host.

## Parameters

| Name | Location | Type | Required | Default | Description |
|------|----------|------|----------|---------|-------------|
| `programId` | path | string | Yes | — | Identifier of the program |

## The core model: code-quality vs deploy

**A pipeline is "code-quality" or "deploy" based on its phases, not its type.**

- **Code quality** = a single `BUILD` phase and **no `DEPLOY` phase**. The server resolves
  `buildTarget = CODE_QUALITY`; code-quality gates run inside the build.
- **Deploy** = `BUILD` + one or more `DEPLOY` phases. Allowed shapes: a single non-prod env
  (e.g. `dev`), or a `stage` → `prod` pair **in that order**. Two arbitrary envs are rejected.

This applies to every code type. To turn any deploy body below into code-quality, drop the
`DEPLOY` phase(s) and keep only `BUILD`. **Production** specifically = a `stage` deploy phase
**then** a `prod` deploy phase.

**Server auto-injects — do NOT send:** a `VALIDATE` phase (prepended at index 0) and, for Skyline
CI_CD, a `BUILD_IMAGE` phase, plus each phase's mandatory step actions. Send only the BUILD/DEPLOY
phases shown below. Unknown or disallowed steps are dropped or rejected by the server.

## Required fields — always vs conditional

| Scope | Required | Notes |
|---|---|---|
| Always | `name` (1–64), `type`, ≥1 `phase`, each `phase.type` | — |
| `BUILD` phase | `repositoryId`, `branch` | repo must be **in-program and READY**; `branch` defaults `master` |
| `BUILD` for FRONT_END/WEB_TIER/CONFIG | `options.codeLocation` | starts `/`, ≤1000 chars; CONFIG defaults `/config` |
| `DEPLOY` phase | `environmentId` | env must be **in-program, functional, and NOT an RDE** |
| `trigger=SCHEDULE` | `triggerSchedule` (cron) | — |

## Cross-field rules (server-enforced)

- Deploy phases: **STAGE must precede PROD**; allowed env shapes are **≤1 deploy env** or exactly the **{stage, prod}** pair. Two arbitrary envs are rejected.
- `ON_COMMIT` is rejected for prod/preprod targets; `ON_PR` is rejected for STANDARD (non-GitHub) repositories.
- A deploy env already claimed by another pipeline of the same build target is rejected.

Resolve `repositoryId` via [getRepositories](./getrepositories.md) (offer only `status==READY`),
`branch` via [getBranches](./getbranches.md) (repo-scoped — fetch only after a repo is chosen), and
`environmentId` via [getEnvironments](./getenvironments.md) (exclude RDE / non-functional).

## Request Body — top-level fields

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `name` | string | Yes | Pipeline name (1–64 chars) |
| `type` | string | Yes | `CI_CD` \| `FRONT_END` \| `WEB_TIER` \| `CONFIG` |
| `trigger` | string | No (default `MANUAL`) | `MANUAL` \| `ON_COMMIT` \| `ON_PR` \| `SCHEDULE` \| `PUSH_UPGRADES` \| `ROLLBACK` \| `RE_EXECUTE` |
| `triggerSchedule` | string | trigger=SCHEDULE only | Cron expression |
| `importantMetricsFailureBehavior` | string | No (default `PAUSE`) | `PAUSE` \| `FAIL` \| `CONTINUE` \| `""` |
| `buildStrategy` | string | **CI_CD only** | `FULL_BUILD` \| `SMART_BUILD`. Never send on WEB_TIER/CONFIG/FRONT_END. |
| `options` | object | **CI_CD with a DEPLOY phase only** | `{ "ignoreWebTierConfig": bool }`. Absent on CI_CD code-quality and on all non-CI_CD types. |
| `phases` | array | Yes | `BUILD` (+ optional `DEPLOY` phases) |

### Field placement rules (from live payloads)

- `buildStrategy` — **CI_CD only.** `SMART_BUILD` for dev/code-quality, `FULL_BUILD` seen on stage→prod.
- top-level `options.ignoreWebTierConfig` — **only CI_CD that has a DEPLOY phase.** Build-only CI_CD omits it entirely.
- BUILD `options.codeLocation` — **WEB_TIER / CONFIG / FRONT_END only** (UI sends `/`; CONFIG defaults to `/config` if omitted). **Never on CI_CD BUILD.**
- `contentAudit` stage step — **CI_CD stage only.**
- stage test steps (`loadTest, productTest, uiTest, functionalTest, deploy`) — CI_CD, WEB_TIER, FRONT_END. **CONFIG stage = `deploy` only.**
- prod DEPLOY steps — **`deploy` only** in captured payloads. `approval` / `schedule` are opt-in, not default.
- `environmentType` — **lowercase** `dev` / `stage` / `prod`. Optional and server-derived from `environmentId`; the UI includes it to match round-tripped payloads.
- DEPLOY phase `name` — `DEPLOY_<environmentId>` for stage and prod; **omitted for the single dev deploy**. Optional.

### Wire-key reference

| Concept | JSON key |
|---|---|
| code type | `type` |
| build strategy | `buildStrategy` (top level, CI_CD only) |
| ignore web tier | `options.ignoreWebTierConfig` ⚠ (top level, CI_CD deploy only) |
| repository | `repositoryId` (on the BUILD phase) |
| branch | `branch` (on the BUILD phase) |
| code location | `options.codeLocation` (on the BUILD phase; non-CI_CD) |
| environment | `environmentId` (on the DEPLOY phase) |
| environment type | `environmentType` (on the DEPLOY phase; lowercase, optional) |
| content audit | step `contentAudit` with `options.pagePaths` |
| canary | `options.canaryDeploymentEnabled` |

> ⚠ **`ignoreWebTierConfig`** is the transmitted key (confirmed in live payloads, and in source:
> field factory `cloudModelFields.ts:203-204` sets `backendName: 'ignoreWebTierConfig'`; wire type
> `Pipeline.ts:26`). UI test fixtures show `ignoreWebTierConfiguration` because they assert the
> form `fieldName`, not the backend name. Use **`ignoreWebTierConfig`** on the wire.

### Enum wire values

- `type`: `CI_CD`, `FRONT_END`, `WEB_TIER`, `CONFIG`
- `trigger`: `MANUAL`, `ON_COMMIT`, `ON_PR`, `SCHEDULE`, `PUSH_UPGRADES`, `ROLLBACK`, `RE_EXECUTE`
- `buildStrategy`: `FULL_BUILD`, `SMART_BUILD`
- `importantMetricsFailureBehavior`: `PAUSE`, `FAIL`, `CONTINUE`, `""`
- phase `type`: `BUILD`, `DEPLOY`
- `environmentType` (lowercase): `dev`, `stage`, `prod`

## Body templates by type

> Substitute real `repositoryId` / `environmentId` / `branch`. `environmentType` and DEPLOY phase
> `name` are optional (server-derived) — shown to match the UI.

### CI_CD

**Code quality (BUILD only — no top-level `options`):**
```json
{
  "name": "test", "trigger": "MANUAL", "type": "CI_CD",
  "buildStrategy": "SMART_BUILD", "importantMetricsFailureBehavior": "PAUSE",
  "phases": [
    { "type": "BUILD", "repositoryId": "154355", "branch": "..." }
  ]
}
```

**Deploy to dev (single non-prod env; no DEPLOY phase `name`):**
```json
{
  "name": "dev", "trigger": "MANUAL", "type": "CI_CD",
  "buildStrategy": "SMART_BUILD", "importantMetricsFailureBehavior": "PAUSE",
  "options": { "ignoreWebTierConfig": false },
  "phases": [
    { "type": "BUILD", "repositoryId": "154355", "branch": "..." },
    { "type": "DEPLOY", "environmentType": "dev", "environmentId": "363423",
      "steps": [ { "name": "deploy", "options": {} } ] }
  ]
}
```

**Deploy stage → prod (full; stage carries `contentAudit`):**
```json
{
  "name": "PROD", "trigger": "MANUAL", "type": "CI_CD",
  "buildStrategy": "FULL_BUILD", "importantMetricsFailureBehavior": "PAUSE",
  "options": { "ignoreWebTierConfig": false },
  "phases": [
    { "type": "BUILD", "repositoryId": "154355", "branch": "..." },
    { "name": "DEPLOY_363964", "type": "DEPLOY", "environmentType": "stage", "environmentId": "363964",
      "steps": [
        { "name": "loadTest" }, { "name": "productTest" }, { "name": "uiTest" },
        { "name": "functionalTest" }, { "name": "deploy", "options": {} },
        { "name": "contentAudit", "options": { "pagePaths": [] } }
      ] },
    { "name": "DEPLOY_363926", "type": "DEPLOY", "environmentType": "prod", "environmentId": "363926",
      "steps": [ { "name": "deploy" } ] }
  ]
}
```

### WEB_TIER

No `buildStrategy`, no top-level `options`. BUILD has `options.codeLocation`. Stage test suite, **no** `contentAudit`.

**Deploy stage → prod:**
```json
{
  "name": "PROD", "trigger": "MANUAL", "type": "WEB_TIER",
  "importantMetricsFailureBehavior": "PAUSE",
  "phases": [
    { "type": "BUILD", "repositoryId": "154355", "branch": "...",
      "options": { "codeLocation": "/" } },
    { "name": "DEPLOY_363964", "type": "DEPLOY", "environmentType": "stage", "environmentId": "363964",
      "steps": [
        { "name": "loadTest" }, { "name": "productTest" }, { "name": "uiTest" },
        { "name": "functionalTest" }, { "name": "deploy", "options": {} }
      ] },
    { "name": "DEPLOY_363926", "type": "DEPLOY", "environmentType": "prod", "environmentId": "363926",
      "steps": [ { "name": "deploy" } ] }
  ]
}
```

**Code quality:** drop both DEPLOY phases, keep BUILD with `options.codeLocation`.

### FRONT_END

Same shape as WEB_TIER (stage test suite, no `contentAudit`, BUILD `codeLocation`).

**Deploy stage → prod:**
```json
{
  "name": "prod", "trigger": "MANUAL", "type": "FRONT_END",
  "importantMetricsFailureBehavior": "PAUSE",
  "phases": [
    { "type": "BUILD", "repositoryId": "154355", "branch": "...",
      "options": { "codeLocation": "/" } },
    { "name": "DEPLOY_363964", "type": "DEPLOY", "environmentType": "stage", "environmentId": "363964",
      "steps": [
        { "name": "loadTest" }, { "name": "productTest" }, { "name": "uiTest" },
        { "name": "functionalTest" }, { "name": "deploy", "options": {} }
      ] },
    { "name": "DEPLOY_363926", "type": "DEPLOY", "environmentType": "prod", "environmentId": "363926",
      "steps": [ { "name": "deploy" } ] }
  ]
}
```

### CONFIG

No `buildStrategy`, no top-level `options`. BUILD has `options.codeLocation` (`/`; defaults to `/config` if omitted). **Stage steps = `deploy` only** (no test steps).

**Deploy stage → prod:**
```json
{
  "name": "prod", "trigger": "MANUAL", "type": "CONFIG",
  "importantMetricsFailureBehavior": "PAUSE",
  "phases": [
    { "type": "BUILD", "repositoryId": "154355", "branch": "...",
      "options": { "codeLocation": "/" } },
    { "name": "DEPLOY_363964", "type": "DEPLOY", "environmentType": "stage", "environmentId": "363964",
      "steps": [ { "name": "deploy", "options": {} } ] },
    { "name": "DEPLOY_363926", "type": "DEPLOY", "environmentType": "prod", "environmentId": "363926",
      "steps": [ { "name": "deploy" } ] }
  ]
}
```

> **Edge Delivery (EDS) and Coding Agent pipelines are not covered** by this reference pending a
> verified contract. Do not construct them from here.

## Usage

```
api_request(
    service="cm",
    path="api/program/{programId}/pipelines",
    method="POST",
    body={"name": "dev", "type": "CI_CD", "trigger": "MANUAL",
          "buildStrategy": "SMART_BUILD", "importantMetricsFailureBehavior": "PAUSE",
          "options": {"ignoreWebTierConfig": false},
          "phases": [
            {"type": "BUILD", "repositoryId": "154355", "branch": "main"},
            {"type": "DEPLOY", "environmentType": "dev", "environmentId": "363423",
             "steps": [{"name": "deploy", "options": {}}]}
          ]},
)
```

## Response

**Success (`201`):** the created pipeline resource (same shape as `GET pipeline`).

```json
{
  "id": "29",
  "programId": "14",
  "name": "dev",
  "trigger": "MANUAL",
  "status": "IDLE",
  "type": "CI_CD",
  "phases": [],
  "_links": {
    "http://ns.adobe.com/adobecloud/rel/program": {},
    "http://ns.adobe.com/adobecloud/rel/execution": {},
    "http://ns.adobe.com/adobecloud/rel/executions": {},
    "http://ns.adobe.com/adobecloud/rel/variables": {},
    "self": {}
  }
}
```

**Failure:** non-2xx status with a validation message in the body. Inspect `body`; do not blind-retry.
