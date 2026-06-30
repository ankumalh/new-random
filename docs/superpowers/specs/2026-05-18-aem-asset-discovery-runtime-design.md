# AEM Asset Discovery Runtime Design

## Goal

Make the discovery skill reliably support the legacy AEM asset search capabilities in one pass while keeping the OpenAPI spec replaceable when Adobe releases a new version.

Runtime reliability is the primary optimization. Documentation maintainability matters, but it should not come at the cost of agents missing asset-specific behavior.

## Core Decision

Use a three-layer documentation model:

1. `plugins/practitioner/discovery/skills/discovery/SKILL.md`
   - Owns generic discovery orchestration.
   - Classifies user intent into assets, content fragments, models, or other supported content types.
   - For asset requests, explicitly requires reading the asset runtime guide and then the current OpenAPI spec.

2. `plugins/practitioner/discovery/skills/discovery/references/assets.md`
   - Owns all asset-specific runtime behavior.
   - Preserves the old agent's asset capabilities: extraction, filter interpretation, OpenAPI query construction, post-processing, retries, pagination, analytics, similarity, and result presentation.
   - Includes examples in the same file as the rules so the agent can use a single asset playbook at runtime.

3. `plugins/practitioner/discovery/skills/discovery/references/api_specs/assets_search.yaml`
   - Remains a vendor/upstream OpenAPI contract.
   - Should be safe to replace from a newly generated or downloaded upstream spec.
   - Should not contain custom agent reasoning, retry policy, natural language examples, or legacy behavior notes.

## Why Not Put Everything in `SKILL.md`

The generic skill already handles multiple content types. Asset search has much richer behavior than the generic flow: MIME normalization, tag and custom-field routing, path handling, publish ambiguity, similarity search, analytics, result shaping, page count post-processing, per-type counts, cursor pagination, and zero-result retries.

Keeping all of that in `SKILL.md` would make the runtime prompt harder to follow and would increase the risk that the agent applies asset-only rules to content fragments or models.

## Why Not Put Behavior in the OpenAPI Spec

The OpenAPI file should be treated as replaceable. If custom examples and agent guidance are placed inside `assets_search.yaml`, future upstream refreshes become fragile because local behavior would be mixed into generated API content.

The spec is the source of truth for:

- Endpoint paths.
- Request and response schemas.
- Valid query clause shapes.
- Field names.
- Clause limits.
- Supported request parameters.

The asset runtime guide is the source of truth for:

- Natural-language interpretation.
- Legacy capability parity.
- Field-selection heuristics.
- Clarification behavior.
- Fallback and retry behavior.
- Post-processing requirements.
- User-facing result summaries.
- Examples that teach the agent how to map user intent to valid OpenAPI bodies.

## `SKILL.md` Design

`SKILL.md` should stay short and procedural.

For asset requests, the workflow should be:

1. Classify the request as an asset request.
2. Require an AEM author URL before calling AEM APIs.
3. Run Phase 2 resolution calls for tags and custom metadata as the current skill already describes.
4. Read `references/assets.md`.
5. Read `references/api_specs/assets_search.yaml`.
6. Build the final asset search request using both files:
   - `assets.md` for interpretation and runtime choices.
   - `assets_search.yaml` for the current API contract.
7. Present results and retry according to asset-specific rules.

The generic skill should not duplicate the full asset behavior tables. It should point to `assets.md` so updates happen in one place.

## `assets.md` Design

`assets.md` should be the asset runtime playbook. It should be explicit enough that an agent can execute complex asset requests without rediscovering old implementation behavior.

Recommended structure:

1. Purpose and source-of-truth rules.
2. When to use asset search.
3. Required runtime inputs.
4. Asset query interpretation.
5. Tag and custom-field resolution.
6. Term partitioning rules.
7. Filter mapping.
8. OpenAPI query construction.
9. Sorting, counts, and pagination.
10. Similarity search.
11. Post-processing.
12. Result presentation.
13. Zero-result retry and clarification behavior.
14. Examples.
15. Spec refresh checklist.

### Source-of-Truth Rule

At the top of `assets.md`, add a clear rule:

> `assets_search.yaml` is the replaceable API contract. This file is the asset runtime guide. After refreshing the OpenAPI spec, verify the examples and field mappings in this file against the new spec before shipping.

### Examples in `assets.md`

Examples should live in `assets.md`, not in `assets_search.yaml`.

Each example should follow a consistent shape:

```text
User request:
"Find approved PNG assets under /content/dam/wknd"

Interpretation:
- content type: assets
- mime type: image/png
- path: /content/dam/wknd
- approval: approved
- text search: omitted unless meaningful terms remain

OpenAPI body:
...

Notes:
- Explain any non-obvious routing or omitted text terms.
```

Examples should cover all high-risk legacy behaviors:

- Plain text asset search.
- Tag-resolved search.
- Custom metadata field search with indexed and non-indexed fields.
- MIME category and exact MIME filtering.
- Multiple file types.
- Folder path filtering.
- Date filters.
- Dimensions and file size.
- Approval status.
- Publish status ambiguity.
- Page count post-processing.
- Filename and user filters.
- Empty and non-empty metadata checks.
- Analytics filters and analytics sorting.
- Per-type result counts.
- Cursor pagination.
- Similarity search.
- Result field projection.
- Zero-result retry cascade.

## OpenAPI Spec Refresh Design

Refreshing `assets_search.yaml` should be low ceremony:

1. Replace the generated/upstream YAML file.
2. Check whether endpoint paths, request schema, query clause limits, field names, sort shape, cursor response fields, and projected fields changed.
3. Update `assets.md` mappings and examples only where the refreshed spec differs.
4. Do not place local examples or agent-only instructions into the refreshed YAML.

If a small local note is needed near the spec, prefer a separate `README.md` beside the spec over modifying generated YAML. The default should be no local edits to `assets_search.yaml`.

## Capability Coverage

The first version of `assets.md` should preserve all old asset capabilities captured in `plugins/practitioner/discovery/aem-assets-existing-capabilities.txt`:

- Natural-language asset detection and theme extraction.
- Text, tag, and semantic search.
- Asset type and format filters.
- Path and folder search.
- Date and time filters.
- Dimension and file size filters.
- Approval and status filters.
- Page count filters.
- Publish and delivery filters.
- Created-by, modified-by, and filename filters.
- Standard and custom metadata filters.
- Metadata presence and display controls.
- Analytics filters and sorting.
- Result counts and per-type quotas.
- Cursor pagination.
- Similarity search.
- Result fields and URL handling.
- Zero-result retry behavior.

The implementation can still be staged internally, but the runtime guide should be designed as the complete target so the agent behavior does not fragment across follow-up documents.

## Error Handling and Clarification

`assets.md` should make ambiguity explicit:

- If AEM author URL is missing, ask for it before AEM API calls.
- If a generic "published" request could mean AEM publish or Dynamic Media publish, ask a clarification question unless a cached preference or explicit wording resolves it.
- If a requested DAM path does not exist and path validation is available, ask the user to choose among similar paths rather than silently searching a broader location.
- If zero results are returned, follow the required retry cascade instead of inventing new retries.
- If a refreshed OpenAPI spec no longer supports a field or clause used in an example, update the example and mapping before relying on it.

## Testing and Review

The design should be validated with documentation and scenario tests:

- Confirm `SKILL.md` routes asset requests to `assets.md`.
- Confirm `assets.md` names every legacy capability from `aem-assets-existing-capabilities.txt`.
- Confirm examples produce OpenAPI bodies that satisfy the current `assets_search.yaml` schema.
- Use representative prompts for high-risk flows:
  - "find approved PNGs under /content/dam/foo"
  - "find product photos with color blue"
  - "show 3 images and 2 videos"
  - "find similar assets to /content/dam/foo/bar.jpg"
  - "show popular expired PDFs with fewer than 10 pages"
  - "find published campaign assets"
- After an OpenAPI spec refresh, re-run the example validation checklist.

## Non-Goals

- Do not redesign the AEM API.
- Do not create a separate asset skill unless the generic discovery skill becomes too large to operate reliably even with `assets.md`.
- Do not store generated OpenAPI examples inside `assets_search.yaml`.
- Do not remove content fragment or model behavior from the generic discovery skill.

## Open Questions

No blocking design questions remain. The accepted direction is:

- Vendor OpenAPI stays replaceable.
- Asset runtime behavior goes into explicit `assets.md`.
- Examples live in the same `assets.md` file.
- All old asset capabilities are represented in one pass.
