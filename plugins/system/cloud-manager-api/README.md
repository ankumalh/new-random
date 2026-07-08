# cloud-manager-api

System plugin providing Adobe Cloud Manager API endpoint documentation (106 endpoints from the official spec, plus 2 undocumented endpoints) for use with the `api_request` tool.

Generated from the official Cloud Manager OpenAPI spec:
- https://raw.githubusercontent.com/AdobeDocs/cloudmanager-api-docs/main/swagger-specs/api.yaml

Two endpoints are **not** in that spec and must be preserved across regenerations (see Regenerating):
- `createpipeline.md` (Create Pipeline) — hand-authored from the Cloud Manager UI behavior.
- `getexecutionfailures.md` (Get Pipeline Execution Failures) — `GET api/program/{programId}/pipeline/{pipelineId}/execution/{executionId}/failures`, present in Cloud Manager's internal API but absent from the public spec this doc set is regenerated from.

## What's included

- `skills/cloud-manager-api/SKILL.md` — usage overview
- `skills/cloud-manager-api/references/cm/` — per-endpoint docs (`_service.md` + endpoint docs)

Every endpoint doc contains: method, full path, query/path parameters, request body schema (for POST/PUT/PATCH), an `api_request` usage example, and the success response.

## Required Deployment Manifest Configuration

Add the following to your manifest's `api_configs`:

```yaml
api_configs:
  cm:
    base_url_env: CM_API_URL              # e.g., https://cloudmanager.adobe.io
    auth_mode: ims
    description: "Adobe Cloud Manager API"
    policy:
      allowed_methods: [GET, POST, PUT, PATCH, DELETE]
```

The `base_url_env` value must be in the platform's SSRF allowlist.

## Usage from other plugins

This plugin is a doc-only reference. Practitioner plugins that need to call Cloud Manager declare `apis: [cm]` in their SKILL.md front matter and depend on this plugin for endpoint discovery:

```yaml
metadata:
  dependencies:
    skills:
      - ref: cloud-manager-api
        required: false      # or true if the practitioner cannot operate without it
```

## Regenerating

To regenerate from a newer version of the spec:

```bash
python3 .claude/skills/swagger-to-docs/scripts/parse_swagger.py \
    <path-to-spec.yaml> \
    -o /tmp/cm_parsed.json \
    --service-name cm \
    --auto-headers authorization x-api-key x-gw-ims-org-id x-sandbox-name x-gw-ims-user-id content-type accept

python3 .claude/skills/swagger-to-docs/scripts/build_api_docs.py \
    -i /tmp/cm_parsed.json \
    -o plugins/system/cloud-manager-api/skills/cloud-manager-api \
    -t .claude/skills/swagger-to-docs/templates \
    --no-readme

# The build script names the output dir from the spec filename — rename to `cm/`:
mv plugins/system/cloud-manager-api/skills/cloud-manager-api/references/<spec-basename> \
   plugins/system/cloud-manager-api/skills/cloud-manager-api/references/cm
```

> **Preserve the undocumented endpoints.** Regenerating overwrites `references/cm/` from the spec
> and will drop `createpipeline.md` and `getexecutionfailures.md` (neither has a spec entry).
> Re-add them afterwards (restore the files and their `_service.md` rows from git), or generate
> into a temp dir and merge.
