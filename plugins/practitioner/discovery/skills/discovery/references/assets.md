# AEM Assets Runtime Guide

`/.ao/skills/discovery/references/api_specs/assets_search.yaml` is the replaceable OpenAPI contract. This file is the concise asset runtime guide. Do not put local examples, legacy behavior notes, retry policy, or agent-only reasoning into the OpenAPI YAML.

Use this guide only after the request is classified as DAM asset search.

## Runtime Flow

1. Require an AEM author URL before any AEM API call.
2. Run the three mandatory Phase 2 setup calls from `SKILL.md` for every asset request: tag search, custom schema metadata, and searchable properties. Even structural-only reports and audits need these calls so tenant-defined metadata dimensions can be resolved before final body construction.
3. Read this file, then read `/.ao/skills/discovery/references/api_specs/assets_search.yaml`.
4. Build and execute the final request as `POST <author-url>/adobe/assets/search?allowUnsafeSearch=true` with a JSON body that follows the current OpenAPI schema. Always include `?allowUnsafeSearch=true` as a query parameter. Do not detour into repo exploration or other skills after asset classification.
5. Apply post-processing for capabilities that are not native OpenAPI query clauses.
6. If the final asset search returns 0 results, first decide whether the request was structural-only. For structural-only searches, stop and report no matches under the explicit constraints. Otherwise read `/.ao/skills/discovery/references/retry_strategies.md` and follow its cascade exactly, capped at four total retry requests.

## Asset Intent

Use asset search for DAM assets, images, photos, videos, audio, PDFs, documents, files, folders under `/content/dam`, asset formats, asset metadata, asset status, asset analytics, asset URLs, or similar-asset requests.

Asset search also covers asset reports and operational questions: counts, inventories, audits, exports, summaries, dashboards, recommendations, shortlists, comparisons, compliance checks, readiness checks, taxonomy or naming hygiene, lifecycle/provenance reviews, Dynamic Media delivery checks, usage/performance reports, and metadata completeness checks. Treat these as requests to build a focused OpenAPI asset search body, not as requests for a different skill.

Default search scope is DAM assets under `/content/dam` when the user does not provide a narrower path, but this is conceptual scope. Do not add a default `repositoryMetadata.repo:ancestors=/content/dam` clause unless the user explicitly asks for that path or folder. Folder samples, path probes, and discovered result paths may confirm ambiguity, but they may not create, replace, or localize an ancestor constraint.

## Query Interpretation

Extract the request into:

- `theme`: semantic subject or visual/business concept.
- `searchString`: exact keyword text.
- `resolved_tags`: tag IDs from Phase 2.
- `custom_fields`: `(field_path, value, searchIndexed, metaType)` assignments inferred from Phase 2 custom-field matches.
- `asset_filters`: MIME, path, dates, size, dimensions, status, publish target, users, filename, metadata presence, analytics, sort, limit, and cursor.
- `display_fields`: extra metadata to show.
- `projected_fields`: response restriction only when the user explicitly asks for only/just specific fields.

Build semantic text from the user's surviving content terms after routing paths, status, MIME/media words, dates, sizes, dimensions, and display/reporting words to structured handling. Treat independent concepts as AND and explicit alternatives as OR within the relevant clause. Do not invent synonyms, hidden domain terms, unstated action verbs, or tag/custom-field values. Copy surviving words into the text exactly as the user wrote them — keep their singular/plural form and spelling. Preserve concrete action verbs inside visual phrases. The Phase 2 resolver `match_query` is built per `SKILL.md` from the raw user request (only stop words, request verbs, the URL, and path/folder scope removed), so it is broader than the final `HYBRID` text and still carries business/metadata dimensions and their state words. Do not reuse the resolver `match_query` as the final text; build the final text with the rules in this file. If `SKILL.md` requires a generic setup-only `match_query` because no final semantic text remains, do not reuse that generic probe in the final search body. For filename-like tokens, follow the filename-like asset handling below before assigning them to a structured filename filter.

For creative or visual discovery, keep `HYBRID` text concise and concrete: subject, action, object/place, named campaign/product/theme, and essential style cues. Drop request filler, broad quality/business-context words, unnamed launch/refresh phrasing, and path-only folder terms unless they are the main distinguishing concept. Keep mood/style adjectives when they are the primary distinguishing style or directly modify the surviving scene; drop secondary atmosphere words when a concrete subject/action/place phrase already carries the intent. After routing a broad media filter, apply two text rules: (1) Specific asset-form words such as logo, icon, banner, packaging, and label are content, not format — always keep them in the text and never map them to a MIME filter. (2) Generic media nouns such as asset, image, photo, picture, shot, video, and document leave the text once the format filter is routed — unless the only remaining word would be a style adjective such as artistic, promotional, or creative; then keep the media noun so the text is not a lone adjective. When a category word such as campaign, report, policy, or brief is attached to a named title, keep the full phrase in the text: "the Spring Fling campaign" stays `Spring Fling campaign`, not just `Spring Fling`. When the user gives numeric width or height values, shape and orientation words such as square, landscape, or portrait are already covered by those numbers: drop the word entirely — no text match, no tag, no extra clause.

Only route a term to `asset_filters.path` when the user supplies an explicit `/content/dam/...` path or clear folder/location wording such as "in the X folder", "under X", "inside X", or "from X folder". Theme phrases such as "artistic images", "stock photos", or named campaigns/products stay semantic unless the user makes them a folder/location constraint.

For pure path-scoped operational requests such as counts, inventories, status reports, metadata audits, usage reports, or folder summaries, treat folder/campaign/brand/product words as scope context only when the same words appear in the `repositoryMetadata.repo:ancestors` path. If a named campaign/product/theme does not appear in the folder path, it is content intent: keep it for Phase 2 resolution or as concise `HYBRID` text, even in status, sync, readiness, audit, or report requests. Do not add a duplicate tag, custom-field filter, raw tag projection, or unfielded match for the same phrase unless the user separately asks to match content, require a tag, or filter a named property value. For discovery, recommendation, shortlist, candidate selection, creative choice, ordinary listing, latest/single-result requests, or published/readiness summaries about a named campaign/product/theme, keep the named concept for Phase 2 resolution. If Phase 2 returns a safe full-cover tag for that named concept, use the tag filter; otherwise keep it as concise `HYBRID` text when it adds content intent beyond folder scope.

Partition each term into exactly one main bucket: tag, custom-field identifier, custom-field value, structured filter, or text search. The default text search mode is `HYBRID` (see search modes below). The only intentional duplication is non-indexed custom-field values, which must also be copied into the text search clause.

Do not create a `match` clause when the remaining text is empty after routing paths, status words, MIME/media words, date/size/dimension constraints, and generic reporting words. Structural-only requests should have only structured clauses such as `term`, `range`, `exists`, `not`, `or`, `sort`, `facets`, and projection.

Structural-only examples include:

- "count assets in this folder" -> ancestor `term`, no text `match`.
- "approved assets" -> `assetMetadata.dam:status=approved`, no text `match`.
- "recent uploads" or "latest assets" -> created-date sort, no text `match` unless another real theme remains.
- "metadata completeness report" -> known metadata `exists` or `not` clauses plus projection, no text `match`.

## Tags And Custom Fields

- Use tag candidates only when the tag title fully covers the user phrase. Standard tags map to `assetMetadata.cq:tags`; prefer them over tag-type custom fields.
- Use a tag filter when Phase 2 returns a safe full-cover tag for the requested concept, including direct "tagged with X" wording. A folder/path ancestor does not substitute for a safe resolved tag when the user's prose names a campaign, product, policy, report, or theme as the object of discovery, selection, recommendation, latest, published, or readiness work. If no safe tag is found, do not substitute generic tag presence; keep X as concise `HYBRID` text, or drop it when X is only folder scope.
- Project `assetMetadata.cq:tags` only for positive tag display/verification requests. Do not project raw tags for tag counts, broad tagging audits, organization checks, or unresolved "tagged for X" phrasing unless the user asks to show/list/inspect tag values.
- Keep named governance, policy, report, campaign, product, or creative titles in Phase 2 when unresolved. Never synthesize tenant tag IDs. If no safe full-cover tag is discovered, keep the title as concise `HYBRID` text or use known structural filters.
- Custom-field resolver output identifies fields, not values. Exact custom-field routing requires explicit field intent, `field=value` wording, or a safely resolved nearby value tied to the field. When the user names a dimension whose words match a resolved field's label and also gives a state or value word for it (for example "any <dimension> failures"), that is explicit field intent: add an exact `term` on the resolved field with the user's state/value word and include the field in projection. Do not turn natural campaign or product titles into exact custom-field filters solely because generic fields such as campaign name or campaign tag were discovered.
- Resolver-discovered fields are candidates, not required filters. Do not add `exists(<field>)` from broad labels such as campaign, brand, compliance, governance, or report unless the user asks for that field to be present, populated, or displayed.
- Do not create a metadata filter when the field or value is ambiguous.
- Do not reuse the same value term across multiple custom fields.
- Remove routed tag phrases and custom field-identifying words from general fulltext.
- Do not turn DAM folder/path segments into tags, custom-field values, or semantic text. Once a word or phrase is consumed by an ancestor/path constraint, do not also use it as a tag, metadata value, or unfielded match unless the user separately asks for that tag or text.
- If tag/custom-field discovery returns no safe candidates or fails but the request has enough known structural filters to build a valid asset search, continue to the final OpenAPI search with those structured filters.
- Indexed custom fields route values to exact `term` filters only. Non-indexed custom fields route values to both exact `term` and a `FULLTEXT` companion match; the `term` remains required.
- Do not copy tag IDs into fulltext and do not use fielded `FULLTEXT` on `assetMetadata.cq:tags` as a fallback for unresolved tags.
- For dropdown/option fields, the exact stored value may differ from the user's phrasing. The custom-field hook does not return allowed values, so pick the closest term and be prepared for Level 1 retry correction if 0 results (see `retry_strategies.md`).
- Audit, compliance, readiness, governance, usage, campaign, and similar business metadata are tenant-defined unless the OpenAPI spec exposes a standard field. Do not hardcode `assetMetadata.<customField>` names or controlled values for these use cases. Use Phase 2 custom-field resolver output to identify the corresponding field, then apply the generic metadata intent mapping below. If no safe matching field is resolved, keep the phrase as concise `HYBRID` text or ask for the metadata field name when a structured audit/filter is required.
- Status-like business words are not automatically standard repository status. Preserve user-named business dimensions in the resolver query and map them only through a safe Phase 2 custom-field match or a standard field documented in the OpenAPI spec.

Use the same primary intent mapping for indexed and non-indexed metadata fields. If the API rejects an unsafe non-indexed query, times out, or returns 0 results, use the normal zero-result retry flow instead of inventing a separate path.

## OpenAPI Construction

Use `assets_search.yaml` for the current schema. Common request fields are:

- `query`: required list of composite clauses, AND-combined.
- `limit`: page size, default 20, clamp to the API range.
- `cursor`: continuation cursor from the previous OpenAPI response.
- `sort`: list of `{ "field": "...", "order": "ASC|DESC" }`.
- `facets`: category counts when requested.
- `projectedFields.includes`: use the minimal count projection for simple count-only requests; otherwise start with the mandatory 9-field default set (see below), then append any additional fields needed for filters, non-empty checks, metadata discovery, or presentation.

Use `limit: 1` for simple count-only requests such as "how many assets are in this folder?" or "how many approved assets?". For these requests, keep `projectedFields.includes` to `repositoryMetadata.repo:path` and read the total from response `search_metadata.totalCount`. Use `limit: 20` by default for reports, inventories, audits, dashboards, exports, summaries, listings, and breakdowns that need visible result fields. Words such as "all" or "all matching" describe the match intent, not a larger first page; keep `limit: 20` and use cursor pagination unless the user gives a number. Do not increase the limit to 50 or more unless the user explicitly asks for that many results.

Final body preflight checklist:

- Endpoint is `POST /adobe/assets/search?allowUnsafeSearch=true`.
- `query` is a non-empty list. Accumulate all requested structural filters; do not let a path/folder clause replace status, MIME, date, metadata, or display intent.
- Use no unfielded `match` unless non-empty semantic/theme text remains after routing structural terms.
- `limit` is `1` for simple count-only requests and `20` by default for report/audit/list/breakdown requests.
- `projectedFields.includes` is `["repositoryMetadata.repo:path"]` for simple count-only requests; otherwise it starts with the full mandatory default set below.
- `sort` appears only for explicit ordering intent; `facets` appears for requested breakdowns by a named field/category and for status overview/check/report requests.
- Status or approval overview/breakdown/report requests, including "check approval status", "status on", "status report", "status breakdown", and "by status", should project the relevant status field. Treat these as status breakdown requests and add a category facet for the requested status field when the current request schema supports it, even when a status filter is also present. For author approval status, use `{"type":"CATEGORY","field":"assetMetadata.dam:status","id":"dam_status","size":25}`. If the user asks only for a count under an explicit status filter, such as "how many approved assets", keep the simple count-only shape and do not project the status field. Do not substitute `assetMetadata.dam:assetStatus` for author approval status unless the user asks for delivery-tier status; if author-status facets are unsupported, project `assetMetadata.dam:status` and explain the facet limitation instead. Ordinary approved-only listings do not need status facets unless the user asks to check, report, summarize, or break down status.
- Generic summaries, inventories, readiness reports, compliance reports, and metadata audits do not imply file-format, status, tag, or compliance facets. Add a facet only when the user asks for a breakdown/counts by that category.
- Before the final body and before each retry, inventory the user's explicit constraints. Path, status, MIME/media, date, size, dimensions, missing/exists, resolved custom metadata, Dynamic Media, filename, analytics, and display requirements must all survive unless the user asked only to display that property or retry policy explicitly permits relaxing an inferred tag/custom-field filter.
- If the final body is structural-only, do not broaden it on 0 results. Path plus status, path plus missing/exists, path plus MIME/date/sort, resolved custom metadata, Dynamic Media, filename, sort, projection, and exact metadata checks are terminal structural searches.
- Once the final body is valid, later 0-result or permission responses must not change explicit path, status, MIME/media, date, missing/exists, resolved custom metadata, Dynamic Media, filename, sort, facet, default projection, or limit constraints. Do not replace exact paths with parent folders, localized child folders, or path fulltext, and do not add an ancestor from a probe result when the user did not provide a path/folder constraint.
- Reject and rebuild any final body that contains an empty `match.text`, rewrites an explicit DAM path, introduces an ancestor from discovery/probe output, drops an explicit media filter, changes a default/report limit without user instruction, or puts a requested known status or resolved custom metadata/missing condition only in projection.

Default result projection for asset search:

- `assetId` must be available in results. The current spec always returns it; include it explicitly only if the spec allows top-level projected fields.
- Include name, path, title, format, created date, created by, modified date, modified by, and file size by default, except for simple count-only requests.
- In projectedFields.includes, field paths must start with `repositoryMetadata.` or `assetMetadata.` directly — never prefix with `metadata.`. For simple count-only requests, include only `repositoryMetadata.repo:path`. For all other asset searches, the default set is mandatory and must appear regardless of query type, filter operators (`term`, `exists`, `range`, etc.), or how many domain-specific fields are also needed. Never drop default fields to "make room" for other fields. The mandatory default set is: `repositoryMetadata.repo:name`, `repositoryMetadata.repo:path`, `assetMetadata.dc:title`, `repositoryMetadata.dc:format`, `repositoryMetadata.repo:createDate`, `repositoryMetadata.repo:createdBy`, `repositoryMetadata.repo:modifyDate`, `repositoryMetadata.repo:modifiedBy`, and `repositoryMetadata.repo:size`. Always start from this full set and append additional fields on top.
- Append a field only when: the user asked to see it, it is a sort field not already in the default set, or it is used in a positive `exists`/value filter and its value explains the match. Approval/status filters and status reports append `assetMetadata.dam:status`.
- Never project a field just because it appears in a filter. Never project: fields inside a `not`/missing check (their value is empty in every result), ancestor/path-scope fields, raw tags, or resolver-discovered fields the user did not ask to see.
- Project `assetMetadata.cq:tags` only when the user asks to show/list/include tags, inspect tag values, or verify non-empty tag presence. Broad tagging, taxonomy, organization-check, missing-tag, or count-only wording does not by itself request raw tag IDs.
- For broad "metadata" audits or summaries without named fields, use exactly the mandatory default set. Do not add extra fields to "show more metadata". Add a field only when the user names it, asks to show it, or it explains a positive `exists`/value filter.
- Discovery/sample projections from metadata-value correction retries must not become the final result projection. Rebuild the final projection from the mandatory default set plus requested display fields.
- When the user asks to show, include, report, audit, summarize, or compare a property or metric without giving a threshold/value condition, add the mapped or resolved field to `projectedFields.includes` and do not add a query clause for that field. This applies to analytics metrics, publish timestamps, tag display, and custom metadata fields resolved from user-named properties.
- A year or date breakdown/report uses the default limit and the date field already present in the default projection unless the user asks for a larger page size, sorting, or a specific additional date field.
- If the user explicitly asks to return only/just specific fields, honor that restriction while preserving any fields required to explain matches correctly.

Clause limits from the current spec:

- Top-level `query`: max 5 items.
- `and` / `or`: max 5 items.
- `not`: exactly 1 child.
- `term`: one field per clause, up to 20 values for that field.

Nest/chunk clauses recursively when a query would exceed these limits.

Search and filter modes:

- **Default for asset text search → `HYBRID`**. `HYBRID` performs keyword-based search AND incorporates semantic matching, combining both search types (lexical and semantic) so the platform can surface assets by conceptual similarity (e.g., "emerald color purse" matching green purses) as well as keyword match.
- Identifier-heavy queries: use `match` with `mode: FULLTEXT` instead of `HYBRID`. This applies to SKUs, product codes, IDs, and number-heavy strings with `-`, `_`, or `:` delimiters because semantic search tokenizes poorly for these lookups.
- **Index-workaround values only (no unresolved user terms) → `FULLTEXT`**. If Phase 2 consumed ALL user terms into tags and custom fields and the text match contains only routed field values for the index workaround, use `FULLTEXT` — semantic matching on bare field values adds noise.
- Do not use `NATURAL_LANGUAGE` for DAM asset search requests. Use `HYBRID` for semantic asset text and `FULLTEXT` only for identifier-heavy or index-workaround cases described here.
- Empty text is not a search mode. If no unresolved text remains, omit `match` completely instead of sending `{"match": {"text": ""}}`.
- Similarity phrase: `match` with `mode: HYBRID`.
- Broad media categories: use fielded `match` with `startsWith` on `repositoryMetadata.dc:format` (for example image, video, audio, or PDF families). Once the media intent is routed, always remove generic media words from unfielded semantic text, keeping the remaining content terms even when only a single modifier remains. Keep only the non-generic part of a creative phrase plus any named title/category word that carries intent; treat trailing media words such as "images" or "shots" as routed format intent, not as part of the theme.
- Exact metadata values: `term`.
- Indexed custom metadata values: `term` only.
- Non-indexed custom metadata values: `term` plus a `FULLTEXT` companion match for the same user value.
- Numeric/date ranges: `range`.
- Non-empty metadata: `exists`.
- Empty/missing metadata: `not` around `exists`.

Projection for presence checks, simple rule:

- `exists` (property is set/non-empty): project the field and show its value.
- `not` + `exists` (property is missing/empty): never project the field. It is empty in every result, so there is nothing to show.

Metadata intent mapping:


| User intent                                           | Primary handling                                                                                                                             |
| ----------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------- |
| property is not set, empty, blank, or missing         | map field, then use `not` around `exists`; do not project the field                                                                          |
| property is set, present, or non-empty                | map field, then use `exists`; include the field in `projectedFields.includes` and show the value                                             |
| property equals X                                     | map field, then use exact `term`; if the field is non-indexed, also copy X into a `FULLTEXT` companion match                                 |
| property equals X or Y                                | map field, then use one exact `term` with both values when they belong to the same field; use OR/chunking only when clause limits require it |
| show/include a property value without filtering on it | add the field to display fields; include it in `projectedFields.includes` when needed so the value is available in results                   |
| date property condition                               | map the date field, normalize the condition to an ISO `range`, and apply it as a metadata date filter                                        |


## Field Mapping

### Core Fields


| Intent                             | OpenAPI field                                               |
| ---------------------------------- | ----------------------------------------------------------- |
| tag                                | `assetMetadata.cq:tags`                                     |
| format/MIME                        | `repositoryMetadata.dc:format`                              |
| author path/folder                 | `repositoryMetadata.repo:ancestors`                         |
| delivery path keyword              | `assetMetadata.xcm:keywords`                                |
| asset ID                           | `assetId`                                                   |
| explicit filename property filter  | `repositoryMetadata.repo:name`                              |
| created date                       | `repositoryMetadata.repo:createDate`                        |
| modified date                      | `repositoryMetadata.repo:modifyDate`                        |
| created by                         | `repositoryMetadata.repo:createdBy`                         |
| modified by                        | `repositoryMetadata.repo:modifiedBy`                        |
| file size                          | `repositoryMetadata.repo:size`                              |
| width                              | `assetMetadata.tiff:ImageWidth`                             |
| height                             | `assetMetadata.tiff:ImageLength`                            |
| expiration date                    | `assetMetadata.prism:expirationDate`                        |
| approval status on author          | `assetMetadata.dam:status`                                  |
| approval status on delivery        | `assetMetadata.dam:assetStatus`                             |
| PDF pages                          | `assetMetadata.dam:numPages`                                |
| Word pages                         | `assetMetadata.dam:pages`                                   |
| property exists / is non-empty     | `{"exists": {"field": "assetMetadata.<field>"}}`            |
| property is empty / does not exist | `{"not": [{"exists": {"field": "assetMetadata.<field>"}}]}` |


For tenant-defined audit/status metadata, use the custom-field resolver instead of hardcoded field names. When a resolver match safely corresponds to the user's requested dimension:

- For value/status filters, use an exact `term` on the resolved OpenAPI field with the user's explicit value or the safest resolved stored value.
- For non-empty checks, use `exists` on the resolved field and include that field in projection.
- For missing/empty checks, use `not` around `exists` on the resolved field; do not project the field.
- For display-only reports, include the resolved field in `projectedFields.includes` without adding a query clause.
- If the user names a business dimension but no safe field is resolved, do not invent an `assetMetadata.*` path or controlled value. Keep the dimension as concise `HYBRID` text, or ask for the exact metadata field when a structured filter is required.

### Metadata Paths


| Input path                     | OpenAPI field                |
| ------------------------------ | ---------------------------- |
| `jcr:content/metadata/<field>` | `assetMetadata.<field>`      |
| `jcr:*`                        | `repositoryMetadata.<field>` |
| `repo:*`                       | `repositoryMetadata.<field>` |
| other namespaced metadata      | `assetMetadata.<field>`      |


### MIME And Format Filters

Use `repositoryMetadata.dc:format` for asset format filters.

For broad media categories such as image, photo, picture, video, and audio, use a fielded `startsWith` match on `repositoryMetadata.dc:format`, omitting `mode` so the API default applies.

Canonical image-folder filter:

```json
{
  "query": [
    {"term": {"repositoryMetadata.repo:ancestors": ["<explicit DAM folder>"]}},
    {"match": {"text": "image/", "fields": ["repositoryMetadata.dc:format"], "operator": "startsWith"}}
  ]
}
```

Common format mappings:


| User words            | Mapping                                             |
| --------------------- | --------------------------------------------------- |
| image, photo, picture | `repositoryMetadata.dc:format` starts with `image/` |
| video                 | `repositoryMetadata.dc:format` starts with `video/` |
| audio                 | `repositoryMetadata.dc:format` starts with `audio/` |
| jpeg, jpg             | `image/jpeg`                                        |
| png                   | `image/png`                                         |
| gif                   | `image/gif`                                         |
| svg                   | `image/svg+xml`                                     |
| webp                  | `image/webp`                                        |
| tiff, tif             | `image/tiff`                                        |
| pdf                   | `application/pdf`                                   |


For exact file formats, human-readable format names, aliases, and raw MIME variants, search `/.ao/skills/discovery/references/asset_mime_types.md` for the relevant user phrase or MIME value and resolve it to the listed MIME values before building the filter.

Use exact `term` filters for known concrete MIME values. Do not put file-type words into semantic `match` text after they have been routed to a MIME filter.

Route broad media filters only from explicit media wording such as image, photo, picture, video, audio, PDF, document, shot, or named file formats. Keep this routing in audits and reports when the media word describes the assets being inspected. Do not infer MIME from mood-only phrases, "scene", "representation", "vibe", "visual style", or qualitative words. Treat landscape and portrait as semantic concepts unless the user gives numeric dimensions or asks for orientation metadata. After routing generic media words to the format filter, always drop them from unfielded text and keep the remaining content terms, even when only a single modifier such as "hero" remains as the theme. Standalone media words such as image, images, photo, photos, picture, pictures, shot, shots, video, or videos are routed format intent, not part of a distinguishing phrase: send them to the corresponding `repositoryMetadata.dc:format` `startsWith` filter and remove them from the text. Do not preserve compound phrases like "hero images", "couple shots", "lifestyle shot", or "product shot" in the semantic text; keep only the non-media modifier ("hero", "couple", "lifestyle", "product") plus the format filter. Exception: when the modifier is only a style adjective such as artistic, promotional, or creative, keep the media noun so the text is not a lone adjective. Asset-form words such as logo, icon, banner, packaging, and label are not media words: keep them in the text and do not map them to a MIME filter.

Exception: do not route extensions inside filename-like tokens to MIME filters. Tokens like `<filename>.pdf`, `<filename>.mp4`, and `<filename>.png` are filename-like search terms unless the user separately asks for PDF, video, image, or another format category.

For page-count filters, apply both `assetMetadata.dam:numPages` and `assetMetadata.dam:pages` as alternatives unless the current API schema guarantees only one indexed page-count field for the requested format.

### Status And Publish


| Intent                                    | Mapping                                                                                                                                                                     |
| ----------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| approved                                  | `assetMetadata.dam:status=approved` on author; `assetMetadata.dam:assetStatus=approved` on delivery                                                                         |
| rejected                                  | `assetMetadata.dam:status=rejected`                                                                                                                                         |
| unapproved                                | not approved or missing status                                                                                                                                              |
| no status                                 | missing `assetMetadata.dam:status`                                                                                                                                          |
| AEM published/replicated                  | `repositoryMetadata.aem:published` date range when available; legacy source fields are `jcr:content/cq:lastReplicated` plus `jcr:content/cq:lastReplicationAction=Activate` |
| Scene7/Dynamic Media Classic published    | `assetMetadata.dam:scene7PublishTimeStamp` date range plus `assetMetadata.dam:scene7FileStatus=PublishComplete`                                                             |
| Dynamic Media sync status/readiness       | `assetMetadata.dam:scene7FileStatus=PublishComplete`; this is separate from Dynamic Media with OpenAPI approval                                                             |
| Dynamic Media with OpenAPI approved       | `assetMetadata.dam:status=approved` plus `repositoryMetadata.repo:modifyDate` as approval-date proxy; legacy source proxy is `jcr:content/jcr:lastModified`                 |
| Dynamic Media published, unspecified type | OR the Scene7/Dynamic Media Classic published group with the Dynamic Media with OpenAPI approved group                                                                      |


If the user says only "published", ask whether they mean AEM publish/replication or Dynamic Media publish unless prior context resolves it. If the user says "Dynamic Media published" without specifying Scene7 or Dynamic Media with OpenAPI, use the combined Dynamic Media OR mapping.

For approval wording, use `assetMetadata.dam:status` by default, including phrases such as "approved for delivery", unless the user explicitly asks for delivery-tier asset status. Questions such as "is this approved?", "are these approved?", "approved X?", "approval for X", or requests for only approved assets on the author tier should add `assetMetadata.dam:status=approved`; do not treat explicit approval questions as display-only status requests. If the approval wording is tied to a tenant-specific business dimension, resolve the corresponding custom field before adding a custom metadata filter.

For publication-status displays or published/unpublished breakdowns, query the requested scope and project `repositoryMetadata.aem:published`; do not filter to either side unless the user asks only for published or only unpublished assets. "Published and unpublished" means show both categories, so do not add either an `exists` or `not exists` publication filter. For "published assets" where the user clearly means AEM publish/replication, use `exists` on `repositoryMetadata.aem:published`; for published-date requests use a `range` on `repositoryMetadata.aem:published`, include that field in projection, and sort on it only when the user asks for newest/latest/oldest published assets.

Keep publish mappings grouped. Scene7/Dynamic Media Classic published is one `and` group containing `assetMetadata.dam:scene7FileStatus=PublishComplete` plus any requested `assetMetadata.dam:scene7PublishTimeStamp` range; do not flatten this pair into separate top-level clauses when both are requested. Dynamic Media published, unspecified type, is an `or` of the Scene7 group and the Dynamic Media with OpenAPI approved group. Project `assetMetadata.dam:scene7PublishTimeStamp` for unspecified Dynamic Media published listings so the Scene7-published branch is explainable, but do not add `exists(scene7PublishTimeStamp)` unless the user asks for timestamp presence.

For Dynamic Media sync status, up-to-date status, Scene7 readiness, Scene7 delivery readiness, or explicit publish-state checks, add a query `term` with `assetMetadata.dam:scene7FileStatus=PublishComplete` — this is a required filter in the query, not just a projected field — and also project that field. Sync-status or up-to-date wording alone does not ask for publish time: project `assetMetadata.dam:scene7PublishTimeStamp` only when the user asks for publish time/date, recency, or ordering by publish time. Do not treat unrelated smart-imaging or generic readiness wording as Dynamic Media sync unless the user says Dynamic Media, Scene7, sync, publish state, or delivery readiness.

For Dynamic Media URL checks, do not invent or depend on custom URL-status metadata. Dynamic Media with OpenAPI URLs are output as `deliveryUrl` for approved assets, so plain requests to list or retrieve Dynamic Media URLs should keep `assetMetadata.dam:status=approved` and let response formatting/post-processing surface `deliveryUrl`. When Dynamic Media URL wording is paired with functioning/available/readiness/delivery-readiness/sync/publish-state wording, gate results with `assetMetadata.dam:scene7FileStatus=PublishComplete` and project that field. Scene7 URLs are output as `scene7DeliveryUrl` only when `assetMetadata.dam:scene7FileStatus=PublishComplete`; use that Scene7 status when the user asks for Scene7 URL availability, functioning/available Scene7 URLs, sync status, publish state, or Scene7 delivery readiness. Broken/missing/functioning URL health cannot be proven as a native OpenAPI query clause unless a tenant-specific field is discovered safely at runtime.

### Analytics

Analytics requires the runtime's analytics gate. If unavailable, say analytics filters cannot be applied.


| Intent             | OpenAPI field                            |
| ------------------ | ---------------------------------------- |
| sites              | `assetMetadata.dc:sites`                 |
| page views         | `assetMetadata.dc:pageViews`             |
| asset views        | `assetMetadata.dc:assetViews`            |
| asset clicks       | `assetMetadata.dc:assetClicks`           |
| click-through rate | `assetMetadata.dc:assetClickThroughRate` |


`min_*` maps to `gte`; `max_*` maps to `lte`. Analytics sorting supports `assetViews`, `pageViews`, `assetClicks`, and `assetClickThroughRate`. Regular sort takes precedence over analytics sort. Positive analytics filters infer descending sort when no sort is provided; negative filters infer ascending sort.

When the user asks to see usage, popularity, performance, view count, reuse, downloads, or frequency without a numeric threshold, treat that as a display/reporting field request rather than an unavailable analytics filter. For generic usage, usage frequency, usage stats, popularity, or performance display, append `assetMetadata.dc:assetViews` by default. The word "frequency" alone does not imply ranked order, tag facets, a larger limit, or tag projection. Append clicks, click-through rate, page views, or sites only when the user names those analytics metrics. Downloads, reuse, reference counts, or tenant-specific usage metrics require a safe custom-field resolver match before adding projection, filters, or missing checks. Only add `range` clauses for explicit numeric conditions, and only add metric sort for explicit ranking, top/bottom, most/least, popular, or sort wording.

### Sort Fields


| User sort | OpenAPI field                        |
| --------- | ------------------------------------ |
| created   | `repositoryMetadata.repo:createDate` |
| modified  | `repositoryMetadata.repo:modifyDate` |
| name      | `repositoryMetadata.repo:name`       |
| title     | `assetMetadata.dc:title`             |
| file size | `repositoryMetadata.repo:size`       |
| width     | `assetMetadata.tiff:ImageWidth`      |
| height    | `assetMetadata.tiff:ImageLength`     |


Normalize order to `ASC` or `DESC`. Default to `DESC` for latest, newest, recent, new asset-type requests, recently uploaded, recently modified, largest, file size, popular, or analytics popularity. Use `repositoryMetadata.repo:createDate DESC` for latest/newest/recent/new asset-type/recently uploaded; use `repositoryMetadata.repo:modifyDate DESC` only when the user says modified, updated, edited, changed, recent changes, recent status changes, or change history and no dedicated change timestamp is available. Latest/newest wording stays on `createDate DESC` even when paired with approval or status terms; approval or status context alone does not switch the sort to `modifyDate`. Use `limit: 1` only when the user clearly asks for one concrete latest/newest asset, file, or result. For latest/newest wording over a category, campaign, package/type, report, or plural result set, keep the default list limit and sort by the matching date. For unqualified "sorted by file size", use `repositoryMetadata.repo:size DESC` so larger assets appear first; use `ASC` only when the user asks for smallest, ascending, or low-to-high size.

Only add a sort clause when the user requests ordering or recency-based result presentation, such as latest, newest, recent, any new assets/shots/files, recently uploaded, recently modified, recent changes, recent status changes, change history, or handoff/review lists ordered by freshness. Do not treat "new" as sort when it describes a business concept, such as new campaign assets, new product launch, or new branding. Do not infer sort from filter types alone. Comparison filters such as "larger than", "smaller than", "fewer than", "expired before", "before", or "after" create `range` clauses only, not `sort`. Folder inventories, bounded date filters, size summaries, metadata audits, usage displays, and compliance reports should not get a sort unless the user explicitly asks for ordering, ranking, or recency presentation.

## Special Handling

### Paths

Validate requested DAM paths when possible. If a path does not exist and similar paths are available, ask the user to choose instead of silently broadening the search. Search descendants under the requested folder. Explicit absolute DAM paths are immutable search constraints, not validation hints: use the exact user-provided path as the `repositoryMetadata.repo:ancestors` value in the final search and every retry. Do not probe parent folders, localized variants, inferred child folders, parent folders plus `repo:path` fulltext, alternate folders, or semantic text as later final searches.

### Filename-Like Asset Mentions

When the user says to find or search for `<name>.<extension>` as a natural-language asset mention, especially with a folder or path scope, do not route the token to an exact `repositoryMetadata.repo:name` term solely because it contains an extension. Keep the folder/path as a required `repositoryMetadata.repo:ancestors` term and use the full filename including the extension as an unfielded `HYBRID` match. Do not add a MIME filter solely from the extension in this pattern.

Use `repositoryMetadata.repo:name` only when the user explicitly asks for an exact filename/name property constraint, such as "filename is X", "name equals X", "exact file named X", or a full DAM asset path that must identify one concrete repository item.

Example:

```json
{
  "query": [
    {"term": {"repositoryMetadata.repo:ancestors": ["<explicit DAM folder>"]}},
    {"match": {"text": "<name>.<extension>", "mode": "HYBRID"}}
  ]
}
```

Wrong for a natural filename lookup:

```json
{
  "query": [
    {"match": {"text": "<name>", "mode": "HYBRID"}},
    {"term": {"repositoryMetadata.dc:format": ["<mime-from-extension>"]}}
  ]
}
```

### Dates

Use ISO 8601 date-time values. Support relative dates, explicit years, open-ended ranges, and metadata date fields. Keep publish dates separate from created, modified, and expiration dates.

Prefer inclusive user-facing boundaries, but encode date-only bounded ranges as half-open intervals. For whole-day, month, quarter, or year requests, including `between X and Y`, `until Y`, and `through Y`, use `gte` for the start and `lt` the day or period after the inclusive end. Use `lte` only when the user gives a precise timestamp upper bound or for numeric size/dimension ranges. Use `gt`/`lt` for clearly exclusive wording such as `strictly after`, `strictly before`, `excluding X`, or `before the start of X`.

For whole-day/month/year ranges, use half-open intervals: `gte` the period start and `lt` the next period start. For example, yesterday is `gte yesterday 00:00:00.000Z` plus `lt today 00:00:00.000Z`; last year is `gte Jan 1` plus `lt next Jan 1`. For explicit `between date A and date B` requests, include date B's whole day by using `gte date A 00:00:00.000Z` plus `lt day-after-date-B 00:00:00.000Z`. Expired assets use `assetMetadata.prism:expirationDate < tomorrow 00:00:00.000Z` so assets expiring today count as expired during the current day.

For date-like metadata properties, map the field through the metadata path rules and use a `range` clause. Business phrasing such as an unexpired license should map to the relevant resolved end-date property when Phase 2 clearly resolves that field.

When the user says "this year" for asset lists, reports, or audits without naming another date field, map it to `repositoryMetadata.repo:createDate >=` January 1 of the current calendar year. Add an upper bound only when the user asks for a whole bounded calendar-year interval or gives an end date. If the user names publish, modified, expiration, or another date property, use the known OpenAPI field or resolved custom date field for that property.

### Dimensions And File Size

Use strict `gt`/`lt` for natural-language comparisons such as `larger than`, `smaller than`, `taller than`, `wider than`, and `shorter than`. Use inclusive `gte`/`lte` for numeric `at least`, `at most`, `between X and Y`, `up to`, and `no more than`. Example: "larger than 2800px" -> `gt: 2800`; "smaller than 3000px" -> `lt: 3000`; "between 2800px and 3000px" -> `gte: 2800, lte: 3000`. Convert file-size units to bytes. Treat exact file-size requests as a narrow range unless the user gives an exact byte value. Treat portrait/landscape as searchable concepts unless the user gives numeric dimensions or explicitly asks for orientation metadata; do not infer image filters, dimension filters, or width/height projection just because qualitative orientation words appear. Do not add a broad image MIME filter merely because the user names image width or image height as dimension fields.

If a shape or orientation word such as square, landscape, or portrait is already expressed by numeric width/height filters in the same request, drop the word completely: no unfielded match, no tag filter, no extra clause for it.

Qualitative words such as high-resolution, high-quality, crisp, sharp, or print-ready do not create width/height filters or dimension projections by themselves. Ask for a numeric threshold if the dimension cutoff matters, or keep the phrase in semantic text when it is part of the visual concept and not merely a generic quality adjective.

### Page Count

Use both `assetMetadata.dam:numPages` and `assetMetadata.dam:pages` as alternatives for page-count filters, even when the prompt names a PDF or Word document, unless the current API schema guarantees only one indexed page-count field for that format. `Fewer than 10 pages` maps to `lte: 9`; avoid adding a lower bound unless the user gives one.

### Metadata Presence

Use `exists` for non-empty/populated fields. Use `not` around `exists` for missing/empty fields. "Have tags" maps to non-empty `assetMetadata.cq:tags` and should project tags for verification. "Untagged", "no tags", "without tags", or "anything untagged" maps to `not` around `exists(assetMetadata.cq:tags)` and should not project raw tags unless the user explicitly asks to display the missing field. "Tagged with X" and "tagged for X" map to tag resolution for X, not generic tag presence.

For "missing X or Y", "missing X or missing Y", or "does not have X or Y", use an `or` of `not exists` clauses for the mapped fields. For "missing X and Y", use separate required `not exists` clauses. Keep the default limit and mandatory projection.

For non-empty checks, include the checked field in `projectedFields.includes` in addition to the mandatory 9-field default set, and show the actual property value in the response so the user can verify why each asset matched.

For empty checks, including audits of named custom metadata fields, do not require the field in `projectedFields.includes` unless the user also asks to display it; absence is the matching condition. The mandatory default set still applies.

For exact custom metadata value lookups, use the primary resolved field only. For non-empty checks where aliases are discovered, OR all known aliases, append each checked field to the mandatory default set in `projectedFields.includes`, and show whichever value matched.

### Duplicate Checks

For duplicate or similar-asset checks, keep the user's folder/path, media, date, status, and default projection constraints as the final search body. Add hash, checksum, or duplicate-evidence fields only when the current OpenAPI spec exposes them or the user asks to inspect those fields. Do not broaden the folder or drop constraints when no duplicates are found; report that no matching duplicates were found under the requested scope.

### Similarity Search

Detect "similar to", "more like this", and explicit reference DAM asset paths. Fetch reference metadata. Prefer `autogen:description` as the similarity phrase. If unavailable, use a 319 rendition signed URL and a vision-capable model to create a concise search phrase.

Build similarity as a `HYBRID` match plus any remaining filters from the user's prompt. Request one extra result, remove the reference asset by normalized path or asset ID, and return the requested count.

### Per-Type Counts

Requests such as "3 images and 2 videos" are implemented after search. Query enough relevant results, retain `repositoryMetadata.dc:format`, de-duplicate by `assetId`, and rank/diversify to satisfy requested counts. Run targeted follow-up searches for missing requested types when appropriate.

### Cursor Pagination

For "show more", reuse the previous asset search body with the saved OpenAPI `cursor`. Do not reinterpret the query. Track `pagination.type = "cursor"`, the returned cursor, `more = bool(cursor)`, and total from `search_metadata.totalCount.total` when present.

Do not automatically request the next cursor page. Fetch another page only when the user explicitly asks for more or the next page.

## Result Presentation

Before listing results, summarize the executed search briefly: resolved tags, metadata assignments, semantic matches, structured filters, and post-processing. Then show concise markdown results with the fields most relevant to the user's request. Mention when more results are available.

Preserve useful result fields for display and post-processing: `assetId`, path, name, repository ID, format, title, description, tags, size, dimensions, dates, users, expiration, approval status, page counts, Scene7 status, requested analytics fields, resolved custom metadata fields, and autogenerated metadata used for ranking.

## Zero Results

When the final OpenAPI asset search returns 0 results:

1. If the final body was structural-only, stop and report no matches under the explicit constraints. Do not run parent-folder probes, localized-path probes, path fulltext, thinner projections, changed limits, or alternate final bodies.
2. Otherwise, read `/.ao/skills/discovery/references/retry_strategies.md`.
3. Follow the retry levels in order.
4. Announce each retry using that file's templates.
5. Stop as soon as a retry returns results.
6. Do not exceed four total retry requests. Count each changed `POST /adobe/assets/search?allowUnsafeSearch=true` retry body as one retry, across all retry levels.

If the final search returns 401 or 403, report the permission or token-scope issue and stop. Do not retry by dropping fields, changing projections or limits, broadening paths, or relaxing user constraints.

Ask for clarification instead of guessing when the AEM author URL is missing, "published" is ambiguous, the requested DAM path is invalid, a custom-field value is unclear, or analytics availability is unknown.

## OpenAPI Refresh Checklist

After replacing `assets_search.yaml`, verify this guide against:

- endpoint path and method
- request body fields
- response cursor and total-count fields
- clause schemas and limits
- field names in the mapping tables
- sort, facet, and projected-field shape
- `HYBRID` match support and default fielded-match behavior
- metadata fields needed for post-processing
