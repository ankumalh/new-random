---
name: discovery
description: >
  Search and discover AEM assets and content fragments. Use this skill when the
  user wants to find, search, browse, list, or retrieve assets or content fragments
  in Adobe Experience Manager (AEM).
apis:
  - aem
metadata:
  version: "1.0.0"
---

# AEM Discovery

> **Tools:** `api_request` (`service="aem"`), `read`, `glob`

## API Catalog

Pick one or more APIs based on the user's intent. **Before calling an API, read its reference spec** using the `read` tool to understand parameters, request format, and response schema.

| API Name | Description | Reference |
|----------|-------------|-----------|
| `assets_search` | Broad DAM asset search via QueryBuilder — metadata, tags, paths, dates, MIME types, dimensions, status | `references/api_specs/assets_search.yaml` |
| `fragments_search` | Search content fragments by model, status, full-text, tags, locale, date ranges | `references/api_specs/fragments_search.yaml` |
| `models_search` | Search content fragment models by name, config folder, status, replication status, tags | `references/api_specs/models_search.yaml` |
| `fragments_list` | List/paginate all content fragments with cursor-based pagination | `references/api_specs/fragments_list.yaml` |
| `fragments_get` | Get a single content fragment by UUID | `references/api_specs/fragments_get.yaml` |
| `models_list` | List/paginate all content fragment models | `references/api_specs/models_list.yaml` |
| `models_get` | Get a single content fragment model by Base64URL ID | `references/api_specs/models_get.yaml` |

## Workflow

### Phase 1: Classify

Analyze the user's query to decide what they're searching for:

- **Assets** → `assets_search` (DAM images, videos, documents, etc.)
- **Content Fragments** → `fragments_search`, `fragments_list`, `fragments_get`
- **Models** → `models_search`, `models_list`, `models_get`

This decision drives which tools and APIs apply in subsequent phases.

### Phase 2: Resolve Tags & Custom Fields

Build a query string from the user's request — extract key themes, filters, categories, descriptors. Drop generic verbs (find, show, get, list).

| User says | Query string |
|-----------|-------------|
| "find landscape holiday photos" | `"landscape holiday photos"` |
| "show approved product images for summer campaign" | `"approved product images summer campaign"` |
| "christmas banners with red background" | `"christmas banners red background"` |

**Before tag or custom-field resolution:** an AEM author URL is **required**. If the user has not provided one yet, ask them for it before proceeding. Do not guess or omit it.

**For every search flow across all content types** — assets, content fragments, pages if available, models when tags are relevant — call `api_request` for tag search. This tag-resolution call is mandatory whenever the user is searching AEM content, and it should run in parallel with any other Phase 2 resolution calls. Pass the plain query string as the shared `match_query` parameter. URL-encode the plain text value only; do not add fuzzy markers, `OR`, or a `fulltext` parameter yourself.

Example:

```text
query string: "landscape holiday photos"
match_query after encoding: "landscape%20holiday%20photos"
```

Call:

```text
api_request(
    service="aem",
    path="<AEM author URL>/bin/querybuilder.json?type=cq:Tag&path=/content/cq:tags&p.hits=selective&p.properties=jcr:path+jcr:title&p.guessTotal=true&p.limit=500&match_query=<url-encoded plain query string>",
    method="GET",
)
```

The discovery plugin's `api_request` PreToolUse hook rewrites this tag request before execution by converting `match_query` into the QueryBuilder `fulltext` fuzzy OR form.

The discovery plugin's `api_request` PostToolUse hook transforms this raw QueryBuilder response into the same visible result shape the old tag resolver returned:

```json
[["Title", "namespace:path"]]
```

Treat that hook-transformed `api_request` output as the resolved tag list. If it returns `[]`, proceed without tag filters.

**For assets only** — also call both custom-field metadata APIs in the same parallel Phase 2 batch as tag resolution. Use the same query string from Phase 2, URL-encoded as the shared hook-only `match_query` parameter. Do not add any `field_match_*` parameters.

```
api_request(
    service="aem",
    path="<AEM author URL>/adobe/repository;resource=metadataschemas?doc=custom-schema&match_query=<url-encoded plain query string>",
    method="GET",
)

api_request(
    service="aem",
    path="<AEM author URL>/adobe/repository;resource=searchableproperties?match_query=<url-encoded plain query string>",
    method="GET",
)
```

The discovery plugin's `api_request` PostToolUse hook transforms each raw custom-field response before the LLM sees it:

- `metadataschemas` returns matched custom fields with `jcr_path`, `fieldLabel`, `metaType`, and optional `fieldDescription`.
- `searchableproperties` returns matched custom fields with the same shape plus `searchIndexed`.

Carry all resolved tags and useful custom-field matches forward. The LLM sees both custom-field outputs and decides which candidates to use; prefer candidates with `searchIndexed` when deciding final asset-search routing. If a custom-field output is `[]`, proceed without matches from that endpoint. If it is an error JSON, surface the error context and do not use that endpoint for filters.

**Note:** Some custom fields are of type `tag` — they store tag IDs as values. If a resolved tag also matches a tag-type custom field, consider assigning the tag ID as that field's value instead of (or in addition to) using it as a `tagid` predicate. Prefer `tagid` predicates by default; treat custom-field assignment as an alternative if `tagid` yields 0 results (see Level 3 in retry strategies).

#### Assigning values to custom fields

The custom-field hook output returns **only field names/paths** (AEM metadata schema custom fields) — it does NOT return values. You must decide which value from the user's query belongs to each matched field, then pair them as `(field, value)` property filters.

Procedure:

1. For each returned custom field, inspect its name, label, and — if present — its allowed values or field type from the tool output. Each field also includes a `searchIndexed` flag (`true` or `false`). Carry this flag forward with the `(field, value)` pair — Phase 4 uses it to decide routing: indexed fields (`true`) go to fulltext only; non-indexed fields (`false`) go to both fulltext and property predicate.
2. Map terms from the user's query to the most appropriate field based on semantic fit (e.g. a color word → a "color" field, a campaign name → a "campaign" field, a status word → a "status" field).
3. Do **not** reuse a term across multiple fields, and do **not** emit a filter for a field with no clear value match — drop the field instead.
4. If the user gives an explicit value (e.g. `status=approved`), use it verbatim. Otherwise pick the closest term from the query.
5. Normalize case/format to match the field's expected value (booleans as `true`/`false`, enums exactly as defined).

#### Term consumption — what gets removed from fulltext

When a custom field match consumes terms from the user's query, those terms must be tracked and removed from fulltext in Phase 4. Two kinds of terms get consumed:

- **Field-identifying terms:** terms that matched the field's name or label and helped identify WHICH field to use. These are NOT search terms — they describe the field, not the content. Remove them from fulltext.
- **Value terms:** terms assigned as the field's value. These are routed by `searchIndexed` in Phase 4 (may or may not appear in fulltext depending on the flag).

Example — user: "find product photos with color blue"
- The custom-field hook returns field `pfe:primary-color` (label: "Color")
- "color" is the **field-identifying term** — it matched the field label. **Remove from fulltext.**
- "blue" is the **value term** — assigned to the field. Routed by `searchIndexed` in Phase 4.
- Remaining for fulltext: `"product photos"` (unresolved terms only).

Each resulting `(field_path, value, searchIndexed)` tuple is routed in Phase 4 based on its `searchIndexed` flag: indexed fields (`true`) go to fulltext only; non-indexed fields (`false`) become a property predicate (e.g. `N_property=<field_path>` + `N_property.value=<value>`) AND their value is copied into fulltext.

Terms that could not be mapped to a tag or a custom field stay in the query string for use as `fulltext` in Phase 4. Field-identifying terms consumed by custom field matching do NOT stay in fulltext.

### Phase 3: Read API Spec

**Wait for Phase 2 to complete before starting this phase.** You need Phase 2 results (resolved tags, custom fields with `searchIndexed` flags, value assignments) to make informed decisions when reading the spec. Do NOT run this in parallel with Phase 2.

Use the `read` tool to load the YAML spec for the content type chosen in Phase 1.

- **Assets** → `read("references/api_specs/assets_search.yaml")`
- **Content Fragments** (search) → `read("references/api_specs/fragments_search.yaml")`
- **Content Fragments** (list) → `read("references/api_specs/fragments_list.yaml")`
- **Content Fragments** (single) → `read("references/api_specs/fragments_get.yaml")`
- **Models** (search) → `read("references/api_specs/models_search.yaml")`
- **Models** (list) → `read("references/api_specs/models_list.yaml")`
- **Models** (single) → `read("references/api_specs/models_get.yaml")`

The spec defines all available parameters, request format, and response schema — use it to map resolved tags and custom-field `(field, value)` pairs onto concrete filter parameters.

### Phase 4: Build and Execute Request

Construct the `api_request` call using parameters and schemas from the spec.

**Partition every term in the query into exactly one bucket — no term appears in more than one:**

| Bucket | Source | Maps to |
|--------|--------|---------|
| Tags | Resolved by `api_request` tag search and the discovery PostToolUse hook | `tagid` predicates (`assets_search`) or `tags` param (`fragments_search`) |
| Custom fields | `(field, value, searchIndexed)` tuples from Phase 2 | routed by `searchIndexed` flag — see pre-flight table below |
| Fulltext | Everything NOT resolved above | `fulltext` parameter |

**Rule: if a term was resolved as a tag OR consumed as a field-identifying term for a custom field (see Phase 2), remove it from `fulltext`. Only truly unresolved terms go into `fulltext`.**

#### Pre-flight: Index-aware field routing

Before building predicates from custom-field matches, check each field's `searchIndexed` flag (returned by the `searchableproperties` hook output):

| `searchIndexed` | Fulltext | Property predicate | Why |
|-----------------|----------|--------------------|-----|
| `true` | YES — add value to `fulltext` | NO — not needed | Field is in search index. Fulltext covers it. Adding a property predicate is redundant. |
| `false` | YES — add value to `fulltext` | YES — add `N_property` / `N_property.value` | Field is NOT in index. Fulltext narrows candidates (fast), property predicate enforces exact match on small set. Without fulltext, property-only scan would timeout. |

If ALL matched custom fields are `searchIndexed: true`, there are no property predicates from custom fields — everything goes through fulltext. This is expected and optimal.

**Performance rule for non-indexed fields:** Custom fields with `searchIndexed: false` need BOTH a property predicate (for exact match) AND their value copied into `fulltext` (to narrow candidates via the index first). Without the fulltext copy, the property predicate alone triggers a full repository scan → timeout. Indexed fields (`searchIndexed: true`) go into `fulltext` only — the index handles them, no property predicate needed.

**Critical: fulltext must never be empty when non-indexed property predicates exist.** If Phase 2 consumed all user terms into tags and custom fields, fulltext may be empty at this point. When routing non-indexed fields (`searchIndexed: false`), their values MUST still be added to `fulltext` — this creates the fulltext parameter, not just appends to it. A query with non-indexed property predicates and no fulltext will timeout. Queries with only tag predicates and no property predicates can have empty fulltext — tags are indexed and don't need fulltext support.

> Important: do not apply this duplication to tag values (tags are indexed via `tagid` predicates — duplicating into fulltext would hurt, not help).

Example — user: "find cat assets with summit-language german and color red"
- Tag resolved: `cat` → `tagid` predicate (NOT in fulltext)
- Custom field `pfe:summit-language` (`searchIndexed: false`) = `german` → property predicate AND `german` added to `fulltext`
- Custom field `pfe:color` (`searchIndexed: true`) = `red` → `red` added to `fulltext` only, NO property predicate
- Final `fulltext`: `"german red"` (non-indexed field value + indexed field value)
- Property predicates: only `pfe:summit-language=german` (the non-indexed one)

- Apply any additional filters (dates, paths, MIME types, etc.) based on the user's query and the spec

## Runtime AEM Server Selection

- Keep `service` as `aem` for all AEM API calls.
- AEM author URL is **required** for every AEM call — tag resolution, custom-field resolution, and final search requests. If the user has not provided an AEM author URL yet, **ask them for it before making any AEM call**. Do not guess, omit, or fall back to a default.
- For every `api_request`, pass the full AEM URL in `path` by combining the author URL with the API endpoint path.
- If the provided host is outside the allowed domains for `aem`, explain that it is not allowed and ask for an allowed AEM host.

```
api_request(
    service="aem",
    path="https://author-p123-e456-cmstg.adobeaemcloud.com/api/assets/search",
    method="GET",
)
```

### Phase 5: Present Results

Before showing results, briefly explain the query that was executed: which terms resolved as tags, which as custom fields (with their assigned values), and what went into fulltext. Then present results as plain markdown text. If pagination is available, offer to fetch more.

### Phase 6: Retry (only if 0 results)

**MANDATORY when result count is 0.** Do NOT invent your own retry strategy.

Required steps:

1. **STOP.** Do not issue another `api_request` yet.
2. Call `read("references/retry_strategies.md")` — required every time results are 0, even if you think you remember the strategies.
3. Follow the 4-level cascade **in order** (Level 1 → 2 → 3 → 4). Each level has a gate condition — skip levels whose gate is false.
4. Stop as soon as any level returns results > 0.
5. Announce each retry to the user using the "Announce" template from the matching level.
6. If all 4 levels return 0, report to the user and ask how to proceed. Do NOT invent additional retries.
7. **Maximum total retries across all levels: 7.** (Level 1 up to 1 per property, Level 2 up to 2 alternative swaps, Level 3 up to 3 (1 AND→OR + 2 drops), Level 4 is 1.) If you hit 7, stop.
