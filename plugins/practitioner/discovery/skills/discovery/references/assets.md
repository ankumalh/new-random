# AEM Assets Runtime Guide

`/.ao/skills/discovery/references/api_specs/assets_search.yaml` is the replaceable OpenAPI contract. This file is the concise asset runtime guide. Do not put local examples, legacy behavior notes, retry policy, or agent-only reasoning into the OpenAPI YAML.

Use this guide only after the request is classified as DAM asset search.

## Runtime Flow

1. Require an AEM author URL before any AEM API call.
2. Run Phase 2 tag/custom-field resolution from `SKILL.md` only when the request has an unresolved semantic theme, tag phrase, or custom-field label/value. For structural-only asset reports and audits, skip resolver calls.
3. Read this file, then read `/.ao/skills/discovery/references/api_specs/assets_search.yaml`.
4. Build and execute the final request as `POST <author-url>/adobe/assets/search?allowUnsafeSearch=true` with a JSON body that follows the current OpenAPI schema. Always include `?allowUnsafeSearch=true` as a query parameter. Do not detour into repo exploration or other skills after asset classification.
5. Apply post-processing for capabilities that are not native OpenAPI query clauses.
6. If the final asset search returns 0 results, first decide whether the request was structural-only. For structural-only searches, stop and report no matches under the explicit constraints. Otherwise read `/.ao/skills/discovery/references/retry_strategies.md` and follow its cascade exactly, capped at four total retry requests.

## Asset Intent

Use asset search for DAM assets, images, photos, videos, audio, PDFs, documents, files, folders under `/content/dam`, asset formats, asset metadata, asset status, asset analytics, asset URLs, or similar-asset requests.

Asset search also covers asset reports and operational questions: counts, inventories, audits, exports, summaries, dashboards, recommendations, shortlists, comparisons, compliance checks, readiness checks, taxonomy or naming hygiene, lifecycle/provenance reviews, Dynamic Media delivery checks, usage/performance reports, and metadata completeness checks. Treat these as requests to build a focused OpenAPI asset search body, not as requests for a different skill.

Default search scope is DAM assets under `/content/dam` when the user does not provide a narrower path, but this is conceptual scope. Do not add a default `repositoryMetadata.repo:ancestors=/content/dam` clause unless the user explicitly asks for that path or folder.

## Query Interpretation

Extract the request into:

- `theme`: semantic subject or visual/business concept.
- `searchString`: exact keyword text.
- `resolved_tags`: tag IDs from Phase 2.
- `custom_fields`: `(field_path, value, searchIndexed, metaType)` assignments inferred from Phase 2 custom-field matches.
- `asset_filters`: MIME, path, dates, size, dimensions, status, publish target, users, filename, metadata presence, analytics, sort, limit, and cursor.
- `display_fields`: extra metadata to show.
- `projected_fields`: response restriction only when the user explicitly asks for only/just specific fields.

Keep multi-word phrases intact and preserve the user's order, hyphenation, punctuation, and singular/plural form for semantic terms that survive routing. Treat independent concepts as AND. Treat explicit alternatives as OR within the relevant clause. Strip generic verbs, generic asset words, filter words, and routed file-type words from general semantic search. For natural-language lookups that mention a filename-like token, follow the filename-like asset handling below before assigning the token to a structured filename filter.

For creative or visual discovery, keep the semantic `HYBRID` text concise and concrete: prefer the subject/action/object/place, explicit asset form, named campaign/product/theme, and one or two essential style terms. When a concrete subject or asset form is present, drop broad mood/filler adjectives unless they are the main distinguishing concept, but keep distinctive user-provided style words that materially distinguish the request. Drop request filler, urgency, report/list words, generic context, generic container nouns, vague quality words, and path-only folder terms. Do not add hidden domain terms that the user did not say, do not replace distinctive user vocabulary with synonyms just to rephrase it, do not build synonym chains, do not reorder surviving terms, and do not force singular/plural or punctuation normalization. Keep asset-form words such as logo, icon, shot, packaging, label, hero image, brief, document, campaign assets, artistic images, or promotional material when dropping them would leave only a vague theme, even if another routed filter also applies. For "like", "perhaps", or "such as" phrasing, anchor the semantic text on the concrete example phrase unless it is only filler.

For path-scoped operational requests such as counts, inventories, status reports, metadata audits, or folder summaries, treat repeated folder/campaign/brand/product words as scope context when they are already represented by `repositoryMetadata.repo:ancestors`. Do not add a duplicate tag, custom-field filter, raw tag projection, or unfielded match for the same phrase unless the user separately asks to match content, require a tag, or filter a named property value. For discovery, recommendation, shortlist, candidate selection, creative choice, or ordinary listing requests, keep a named campaign/product/theme as concise `HYBRID` text when it adds content intent beyond the folder scope, even if the same name appears in the folder path.

Partition each term into exactly one main bucket: tag, custom-field identifier, custom-field value, structured filter, or text search. The default text search mode is `HYBRID` (see search modes below). The only intentional duplication is non-indexed custom-field values, which must also be copied into the text search clause.

Do not create a `match` clause when the remaining text is empty after routing paths, status words, MIME/media words, date/size/dimension constraints, and generic reporting words. Structural-only requests should have only structured clauses such as `term`, `range`, `exists`, `not`, `or`, `sort`, `facets`, and projection.

Structural-only examples include:

- "count assets in this folder" -> ancestor `term`, no text `match`.
- "approved assets" -> `assetMetadata.dam:status=approved`, no text `match`.
- "recent uploads" or "latest assets" -> created-date sort, no text `match` unless another real theme remains.
- "metadata completeness report" -> known metadata `exists` or `not` clauses plus projection, no text `match`.

## Tags And Custom Fields

- Use tag candidates only when the tag title fully covers the user phrase. Reject partial-cover or unsafe tag paths.
- Standard tags map to `assetMetadata.cq:tags`.
- If a resolved tag also matches a tag-type custom field, prefer standard tags first and keep custom tag-field routing as a retry alternative.
- Use tag filters whenever Phase 2 returns a safe full-cover tag candidate for the user's requested concept; explicit tag wording is sufficient but not required. Phrases such as "tagged with X", "has tag X", and "with tag X" are direct tag intent, while "tagged for X" and "assets for X" may still use a tag filter when the resolver returns a full-cover tag for X.
- If no safe full-cover tag is discovered for "tagged for X" or a named campaign/product/theme, do not substitute `exists(assetMetadata.cq:tags)`. Use concise `HYBRID` text for X, or no extra clause when X is already only folder scope and the user did not ask to verify tag presence.
- If a resolver returns a full-cover tag for a requested governance, policy, theme, campaign, product, or creative phrase, use the tag term and remove that phrase from unfielded text. Reject loose or partial tag matches instead of falling back to tag IDs, fielded fulltext, or guessed metadata.
- Named governance, policy, report, campaign, product, or creative titles are not generic reporting filler. Keep them in Phase 2 resolution when they are unresolved concepts, but never synthesize tenant tag IDs. If no safe full-cover tag is discovered, keep the title as concise `HYBRID` text or use known structural filters.
- Custom-field resolver output identifies fields, not values. Assign values only from clear nearby user terms or explicit `field=value` wording.
- Natural campaign or product titles should not become exact custom-field filters solely because Phase 2 discovered generic fields such as campaign name or campaign tag. Exact custom-field routing requires explicit field intent, `field=value` wording, or a safely resolved value tied to the field.
- Resolver-discovered fields are candidates, not required filters. Do not add `exists(<field>)` from broad labels such as campaign, brand, compliance, governance, or report unless the user asks for that field to be present, populated, or displayed.
- Do not create a metadata filter when the field or value is ambiguous.
- Do not reuse the same value term across multiple custom fields.
- Remove tag phrases and custom field-identifying words from general fulltext.
- Do not turn DAM folder/path segments into tags, custom-field values, or semantic text. Once a word or phrase is consumed by an ancestor/path constraint, do not also use it as a tag, metadata value, or unfielded match unless the user separately asks for that tag or text.
- If tag/custom-field discovery returns no safe candidates or fails but the request has enough known structural filters to build a valid asset search, continue to the final OpenAPI search with those structured filters.
- Indexed custom fields (`searchIndexed: true`) route their value to an exact OpenAPI `term` filter only. Do not also copy the value into unfielded `FULLTEXT`.
- Non-indexed custom fields (`searchIndexed: false`) route their value to both an exact OpenAPI `term` filter and a `FULLTEXT` companion match. Keep the `term` filter as a required structured constraint; the `FULLTEXT` copy is an index workaround, not a replacement or optional OR leg.
- Do not copy tag IDs into fulltext and do not use fielded `FULLTEXT` on `assetMetadata.cq:tags` as a fallback for unresolved tags.
- For dropdown/option fields, the exact stored value may differ from the user's phrasing (e.g., user says "german" but the field stores "German" or "de-DE"). The custom-field hook does not return allowed values, so pick the closest term and be prepared for Level 1 retry correction if 0 results (see `retry_strategies.md`).

Use the same primary intent mapping for indexed and non-indexed metadata fields. If the API rejects an unsafe non-indexed query, times out, or returns 0 results, use the normal zero-result retry flow instead of inventing a separate path.

## OpenAPI Construction

Use `assets_search.yaml` for the current schema. Common request fields are:

- `query`: required list of composite clauses, AND-combined.
- `limit`: page size, default 20, clamp to the API range.
- `cursor`: continuation cursor from the previous OpenAPI response.
- `sort`: list of `{ "field": "...", "order": "ASC|DESC" }`.
- `facets`: category counts when requested.
- `projectedFields.includes`: always start with the mandatory 9-field default set (see below), then append any additional fields needed for filters, non-empty checks, metadata discovery, or presentation.

Use `limit: 20` by default for all asset searches, including count, report, inventory, audit, dashboard, export, and summary requests. Do not reduce the limit to 1 for "how many" or "count" requests; the API response metadata can provide totals while the result page remains useful. Use `limit: 1` only when the user asks for a single item or a superlative single result such as "the latest asset" or "newest file". Words such as "all" or "all matching" describe the match intent, not a larger first page; keep `limit: 20` and use cursor pagination unless the user gives a number. Do not increase the limit to 50 or more unless the user explicitly asks for that many results.

Final body preflight checklist:

- Endpoint is `POST /adobe/assets/search?allowUnsafeSearch=true`.
- `query` is a non-empty list. Accumulate all requested structural filters; do not let a path/folder clause replace status, MIME, date, metadata, or display intent.
- Use no unfielded `match` unless non-empty semantic/theme text remains after routing structural terms.
- `limit` is `20` by default for count/report/audit/list requests.
- `projectedFields.includes` starts with the full mandatory default set below.
- `sort` appears only for explicit ordering intent; `facets` appears only for requested breakdowns.
- Status or approval overview/breakdown/report requests, including "check approval status", "what is their approval status", "status on", "status report", "status breakdown", and "by status", should project the relevant status field. When the current OpenAPI spec supports `assetMetadata.dam:status` facets, add `{"type":"CATEGORY","field":"assetMetadata.dam:status","id":"dam_status","size":25}`. Ordinary approved-only listings or simple counts do not need facets unless the user asks to check, report, summarize, or break down status.
- Before the final body and before each retry, inventory the user's explicit constraints. Path, status, MIME/media, date, size, dimensions, missing/exists, lifecycle, usage-rights, referenced-asset, Dynamic Media, filename, analytics, and display requirements must all survive unless the user asked only to display that property or retry policy explicitly permits relaxing an inferred tag/custom-field filter.
- If the final body is structural-only, do not broaden it on 0 results. Path plus status, path plus missing/exists, path plus unreferenced/reference count, path plus integrity/compliance status, path plus MIME/date/sort, known mapped metadata, Dynamic Media, filename, sort, projection, and exact metadata checks are terminal structural searches.
- Once the final body is valid, later 0-result or permission responses must not change explicit path, status, MIME/media, date, missing/exists, known mapped metadata, Dynamic Media, filename, sort, facet, default projection, or limit constraints. Do not replace exact paths with parent folders, localized child folders, or path fulltext.
- Reject and rebuild any final body that contains an empty `match.text`, rewrites an explicit DAM path, drops an explicit media filter, changes a default/report limit without user instruction, or puts a requested known status/compliance/missing condition only in projection.

Default result projection for asset search:

- `assetId` must be available in results. The current spec always returns it; include it explicitly only if the spec allows top-level projected fields.
- Include name, path, title, format, created date, created by, modified date, modified by, and file size by default.
- In projectedFields.includes, field paths must start with `repositoryMetadata.` or `assetMetadata.` directly — never prefix with `metadata.`. The default set is mandatory and must appear in every asset search request's `projectedFields.includes`, regardless of query type, filter operators (`term`, `exists`, `range`, etc.), or how many domain-specific fields are also needed. Never drop default fields to "make room" for other fields. The mandatory default set is: `repositoryMetadata.repo:name`, `repositoryMetadata.repo:path`, `assetMetadata.dc:title`, `repositoryMetadata.dc:format`, `repositoryMetadata.repo:createDate`, `repositoryMetadata.repo:createdBy`, `repositoryMetadata.repo:modifyDate`, `repositoryMetadata.repo:modifiedBy`, and `repositoryMetadata.repo:size`. Always start from this full set and append additional fields on top.
- Append fields needed for visible result explanation, reports, requested display columns, sort fields not already defaulted, and non-structural filter values that should be shown to the user. These are appended to the mandatory default set above and do not replace any part of it. Approval/status filters and status reports should append `assetMetadata.dam:status` so the response can show why each asset matched.
- Do not append projection fields solely because they were used for structural routing or internal matching. Do not project ancestor/path-scope fields. Do not project raw tag IDs (`assetMetadata.cq:tags`) unless the user explicitly asks to show tags. Do not project fields used only inside missing/empty checks unless the field is separately requested for display.
- Broad tagging, taxonomy, or organization-check wording is audit context, not a request to display raw tag IDs. Project `assetMetadata.cq:tags` only when the user asks to show/list/include tags, inspect tag values, or verify non-empty tag presence. Do not project raw tags for missing/untagged checks unless the user also explicitly asks to display tag values.
- For vague requests to inspect, audit, or summarize "metadata" without naming fields, keep the mandatory default set and append only fields tied to explicit filters, requested metrics, or known mapped audit dimensions. Do not bulk-add tags, keywords, machine keywords, creator variants, status fields, dimensions, campaign fields discovered by resolvers, or compliance-adjacent fields just because the request is broad.
- Resolver-discovered fields are not display fields by themselves. Project a custom metadata field only when the user names that field, asks to show it, or the field is needed to explain a non-empty/value filter. If the user names a custom metadata field in a missing/empty audit or report, append that named custom field to projection even though the filter is `not exists`, so the audited column is explicit; do not do this for generic standard missing checks.
- Discovery/sample projections from metadata-value correction retries must not become the final result projection. Rebuild the final projection from the mandatory default set plus requested display fields.
- When the user asks to show, include, report, audit, summarize, or compare a property or metric without giving a threshold/value condition, add the mapped field to `projectedFields.includes` and do not add a query clause for that field. This applies to analytics metrics, usage/reuse/download metrics, publish timestamps, lifecycle/compliance/status fields, comments, and tag display.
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
- Broad media categories: use fielded `match` with `startsWith` on `repositoryMetadata.dc:format` (for example image, video, audio, or PDF families). If the media word is part of a meaningful creative phrase such as a shot type, asset type phrase, or campaign theme, keep that phrase in the unfielded semantic text as well; do not over-shorten the user's theme.
- Exact metadata values: `term`.
- Indexed custom metadata values: `term` only.
- Non-indexed custom metadata values: `term` plus a `FULLTEXT` companion match for the same user value.
- Numeric/date ranges: `range`.
- Non-empty metadata: `exists`.
- Empty/missing metadata: `not` around `exists`.

When an `exists` clause is used because the user asked for a property to be non-empty or set, add that checked field to `projectedFields.includes` and surface its actual value in the results. Do not use projection for empty/missing checks unless another part of the request needs it.

Metadata intent mapping:


| User intent                                           | Primary handling                                                                                                                             |
| ----------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------- |
| property is not set, empty, blank, or missing         | map field, then use `not` around `exists`                                                                                                    |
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
| alt text                           | `assetMetadata.altText`                                     |
| thumbnail URL                      | `assetMetadata.thumbnailUrl`                                |
| preview URL                        | `assetMetadata.previewUrl`                                  |
| download count                     | `assetMetadata.downloadCount`                               |
| reference count / reuse count      | `assetMetadata.referenceCount`                              |
| referenced asset marker            | `assetMetadata.referencedAsset`                             |
| exact referenced asset             | `assetMetadata.referencedAsset` term                        |
| unreferenced / unused by pages      | `assetMetadata.referenceCount=0`                            |
| lifecycle / retired status         | `assetMetadata.lifecycleStatus`                             |
| brand compliance status            | `assetMetadata.brandComplianceStatus`                       |
| brand standards / brand compliant  | `assetMetadata.brandComplianceStatus`                       |
| brand color status                 | `assetMetadata.brandColorStatus`                            |
| usage rights status                | `assetMetadata.usageRightsStatus`                           |
| visual consistency status          | `assetMetadata.visualConsistencyStatus`                     |
| filename compliance status         | `assetMetadata.filenameComplianceStatus`                    |
| filename/path special characters   | `assetMetadata.filenameComplianceStatus=non-compliant`      |
| integrity / corruption status      | `assetMetadata.integrityStatus`                             |
| reviewer comments                  | `assetMetadata.reviewerComments`                            |
| campaign marker                    | `assetMetadata.campaignTag`                                 |
| property exists / is non-empty     | `{"exists": {"field": "assetMetadata.<field>"}}`            |
| property is empty / does not exist | `{"not": [{"exists": {"field": "assetMetadata.<field>"}}]}` |


Common audit/status value mappings:

- Brand standards, brand alignment, brand-compliant, match brand standards, meet brand standards, conform to brand standards, or fit brand standards -> include `assetMetadata.brandComplianceStatus` so the status is visible. Add `assetMetadata.brandComplianceStatus=approved` when the user asks for assets that are aligned, compliant, approved, matched, meet, conform to, or fit standards; for open review questions such as "are these aligned with brand standards?", project the field without filtering. Do not map generic "brand assets" to arbitrary custom brand-exists fields; keep "brand" as semantic text, folder context, or a compliance status only when standards/compliance wording is present.
- Brand color or color-palette correctness/status -> project `assetMetadata.brandColorStatus`; filter it only when the user names a required or problematic status.
- Visual consistency discrepancies/issues/problems -> `assetMetadata.visualConsistencyStatus=discrepancy`; include the field. Question wording such as "any discrepancies?" is still a filter request for discrepant assets, not merely a display request.
- Usage rights approved/cleared -> `assetMetadata.usageRightsStatus=approved`; include the field. If the user asks for approved assets, approved usage-rights assets, or whether an asset is approved for usage rights, also preserve the normal author approval filter `assetMetadata.dam:status=approved` unless they explicitly mean only the rights metadata status. Missing/expired/blocked usage rights should use the corresponding explicit status only when stated or discovered safely.
- Generic compliance, governance, audit, readiness, or health wording does not by itself select a specific compliance metadata field. Use a specific compliance field only when the user names that dimension, such as brand compliance, filename compliance, integrity, usage rights, or visual consistency; otherwise use safe tag/custom-field resolution or concise semantic text.
- Do not stem or normalize controlled status-like metadata values casually. Preserve explicit values when the field defines them; for integrity/corruption requests, use the canonical stored adjective such as `assetMetadata.integrityStatus=corrupted` when the user asks for corrupted or corrupt files.
- Retired or deprecated assets -> `assetMetadata.lifecycleStatus=retired` or `assetMetadata.lifecycleStatus=deprecated`, matching the user's wording; include lifecycle status for lifecycle reports.
- Weird, invalid, problematic, or special-character filenames/paths -> `assetMetadata.filenameComplianceStatus=non-compliant`; include the field. Filename compliance checks should not create empty text matches; use the compliance term plus any explicit path/media/status constraints.
- Exact referenced-asset lookups -> `assetMetadata.referencedAsset` term with the provided asset name or path. Unreferenced, unused, not referenced by pages, or no page references -> `assetMetadata.referenceCount=0`; include `assetMetadata.referenceCount`. Do not substitute `exists(assetMetadata.referencedAsset)` for unreferenced checks; that represents the opposite class.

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
    {"term": {"repositoryMetadata.repo:ancestors": ["/content/dam/agent-test"]}},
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

Route broad media filters only from explicit media wording such as image, photo, picture, video, audio, PDF, document, stock image, product image, office shot, lifestyle shot, asset shot, or named file formats. Keep this routing even in metadata audits or reports when the media word describes the assets being inspected. Phrases such as stock images, product images, approved images, artistic images, and image assets require the image MIME filter even when the semantic text also keeps a distinctive phrase. Do not infer an image/MIME filter from mood-only phrases, "scene", "representation", "vibe", "visual style", or qualitative words. Treat words such as landscape and portrait as semantic concepts unless the user gives numeric dimensions or explicitly asks for orientation metadata. Asset/photo phrases containing "shot" imply image media; route the media filter, then keep the full phrase in semantic text only when the shot type or surrounding words are distinctive. After routing image/photo/video/shot words to MIME, remove generic media words from unfielded text unless they are part of a distinguishing phrase such as hero image, lifestyle shot, office shot, artistic images, or product shot.

Exception: do not route extensions inside filename-like tokens to MIME filters. `launchbrief.pdf`, `introclip.mp4`, and `productshot.png` are filename-like search terms unless the user separately asks for PDF, video, image, or another format category.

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

For approval wording, use `assetMetadata.dam:status` by default, including phrases such as "approved for delivery", unless the user explicitly asks for delivery-tier asset status. Questions such as "is this approved?", "are these approved?", "approved X?", or requests for only approved assets on the author tier should add `assetMetadata.dam:status=approved`; do not treat explicit approval questions as display-only status requests.

For publication-status displays or published/unpublished breakdowns, query the requested scope and project `repositoryMetadata.aem:published`; do not filter to either side unless the user asks only for published or only unpublished assets. "Published and unpublished" means show both categories, so do not add either an `exists` or `not exists` publication filter. For "published assets" where the user clearly means AEM publish/replication, use `exists` on `repositoryMetadata.aem:published`; for published-date requests use a `range` on `repositoryMetadata.aem:published`, include that field in projection, and sort on it only when the user asks for newest/latest/oldest published assets.

Keep publish mappings grouped. Scene7/Dynamic Media Classic published is one `and` group containing both `assetMetadata.dam:scene7FileStatus=PublishComplete` and any `assetMetadata.dam:scene7PublishTimeStamp` date range. Preserve that group through retries; do not flatten it or drop either child when the user requested Scene7/Dynamic Media Classic published dates. Dynamic Media published, unspecified type, is an `or` of the Scene7 group and the Dynamic Media with OpenAPI approved group; do not add `exists(scene7PublishTimeStamp)` unless the user asks for timestamp presence.

For Dynamic Media sync status, Scene7 readiness, Scene7 delivery readiness, or explicit publish-state checks, gate results with `assetMetadata.dam:scene7FileStatus=PublishComplete` and project `assetMetadata.dam:scene7FileStatus` so the status can be shown. Do not use Dynamic Media with OpenAPI approval as the sync/readiness signal, and do not invent custom sync-status metadata. Project `assetMetadata.dam:scene7PublishTimeStamp` only when the user asks for publish time, publish date, recency, or ordering by publish time.

For Dynamic Media URL checks, do not invent or depend on custom URL-status metadata. Dynamic Media with OpenAPI URLs are output as `deliveryUrl` for approved assets, so plain Dynamic Media URL availability requests should keep `assetMetadata.dam:status=approved` and let response formatting/post-processing surface `deliveryUrl`; do not add or project Scene7 status for plain OpenAPI URL requests. Scene7 URLs are output as `scene7DeliveryUrl` only when `assetMetadata.dam:scene7FileStatus=PublishComplete`; use that Scene7 status when the user asks for Scene7 URL availability, functioning/available Scene7 URLs, sync status, publish state, or Scene7 delivery readiness. Broken/missing/functioning URL health cannot be proven as a native OpenAPI query clause unless a tenant-specific field is discovered safely at runtime.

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

When the user asks to see usage, popularity, performance, view count, reuse, downloads, or frequency without a numeric threshold, treat that as a display/reporting field request rather than an unavailable analytics filter. For generic usage, usage frequency, usage stats, popularity, or performance display, append `assetMetadata.dc:assetViews` by default. The word "frequency" alone does not imply ranked order. Append `assetMetadata.downloadCount` only when the user names downloads or download frequency; append `assetMetadata.referenceCount`, clicks, click-through rate, page views, or sites only when the user names those metrics. Only add `range` clauses for explicit numeric conditions, and only add metric sort for explicit ranking, top/bottom, most/least, popular, or sort wording.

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


Normalize order to `ASC` or `DESC`. Default to `DESC` for latest, newest, recent, recently uploaded, recently modified, largest, file size, popular, or analytics popularity. Use `repositoryMetadata.repo:createDate DESC` for latest/newest/recently uploaded; use `repositoryMetadata.repo:modifyDate DESC` only when the user says modified, updated, edited, or changed. For unqualified "sorted by file size", use `repositoryMetadata.repo:size DESC` so larger assets appear first; use `ASC` only when the user asks for smallest, ascending, or low-to-high size.

Only add a sort clause when the user requests ordering or recency-based result presentation, such as latest, newest, recent, recently uploaded, recently modified, or handoff/review lists ordered by freshness. Bare wording such as "new assets" or "any new assets" is not enough for sorting unless the user asks for newest/latest/recently uploaded results, ordering, or freshness-ranked presentation. Do not infer sort from filter types alone. Comparison filters such as "larger than", "smaller than", "fewer than", "before", or "after" create `range` clauses only, not `sort`. Folder inventories, bounded date filters, size summaries, metadata audits, usage displays, and compliance reports should not get a sort unless the user explicitly asks for ordering, ranking, or recency presentation.

## Special Handling

### Paths

Validate requested DAM paths when possible. If a path does not exist and similar paths are available, ask the user to choose instead of silently broadening the search. Search descendants under the requested folder. Explicit absolute DAM paths are immutable search constraints, not validation hints: use the exact user-provided path as the `repositoryMetadata.repo:ancestors` value in the final search and every retry. Do not probe parent folders, localized variants, inferred child folders, parent folders plus `repo:path` fulltext, alternate folders, or semantic text as later final searches.

### Filename-Like Asset Mentions

When the user says to find or search for `<name>.<extension>` as a natural-language asset mention, especially with a folder or path such as "in the agent-test folder", do not route the token to an exact `repositoryMetadata.repo:name` term solely because it contains an extension. Keep the folder/path as a required `repositoryMetadata.repo:ancestors` term and use the full filename including the extension as an unfielded `HYBRID` match. Do not add a MIME filter solely from the extension in this pattern.

Use `repositoryMetadata.repo:name` only when the user explicitly asks for an exact filename/name property constraint, such as "filename is X", "name equals X", "exact file named X", or a full DAM asset path that must identify one concrete repository item.

Example:

```json
{
  "query": [
    {"term": {"repositoryMetadata.repo:ancestors": ["/content/dam/agent-test"]}},
    {"match": {"text": "campaignbrief.pdf", "mode": "HYBRID"}}
  ]
}
```

Wrong for a natural filename lookup:

```json
{
  "query": [
    {"match": {"text": "campaignbrief", "mode": "HYBRID"}},
    {"term": {"repositoryMetadata.dc:format": ["application/pdf"]}}
  ]
}
```

### Dates

Use ISO 8601 date-time values. Support relative dates, explicit years, open-ended ranges, and metadata date fields. Keep publish dates separate from created, modified, and expiration dates.

Prefer inclusive user-facing boundaries. Use `gte`/`lte` for `between X and Y`, `since X`, `until Y`, `through Y`, and date-only phrasing such as `after 2025-01-01` when the user likely means from that day onward. Use `gt`/`lt` only for clearly exclusive wording such as `strictly after`, `strictly before`, `excluding X`, or `before the start of X`.

For whole-day/month/year ranges, use half-open intervals: `gte` the period start and `lt` the next period start. For example, yesterday is `gte yesterday 00:00:00.000Z` plus `lt today 00:00:00.000Z`; last year is `gte Jan 1` plus `lt next Jan 1`. For explicit `between date A and date B` requests, include date B's whole day by using `gte date A 00:00:00.000Z` plus `lt day-after-date-B 00:00:00.000Z`. Expired assets use `assetMetadata.prism:expirationDate < tomorrow 00:00:00.000Z` so assets expiring today count as expired during the current day.

For date-like metadata properties, map the field through the metadata path rules and use a `range` clause. Business phrasing such as "license is not expired" should map to the relevant end-date property, for example `licenseEndDate >= now`, when Phase 2 clearly resolves that field.

When the user says "this year" for asset lists, reports, or audits without naming another date field, map it to `repositoryMetadata.repo:createDate >=` January 1 of the current calendar year. Add an upper bound only when the user asks for a whole bounded calendar-year interval or gives an end date. If the user names publish, modified, expiration, lifecycle, or another date property, use that named date field instead.

### Dimensions And File Size

Use strict `gt`/`lt` for natural-language comparisons such as `larger than`, `smaller than`, `taller than`, `wider than`, and `shorter than`. Use inclusive `gte`/`lte` for `at least`, `at most`, `between X and Y`, `up to`, and `no more than`. Example: "larger than 2800px" -> `gt: 2800`; "smaller than 3000px" -> `lt: 3000`; "between 2800px and 3000px" -> `gte: 2800, lte: 3000`. Convert file-size units to bytes. Treat exact file-size requests as a narrow range unless the user gives an exact byte value. Treat portrait/landscape as searchable concepts unless the user gives numeric dimensions; do not project width or height just because qualitative orientation words appear.

Qualitative words such as high-resolution, high-quality, crisp, sharp, or print-ready do not create width/height filters or dimension projections by themselves. Ask for a numeric threshold if the dimension cutoff matters, or keep the phrase in semantic text when it is part of the visual concept.

### Page Count

Use both `assetMetadata.dam:numPages` and `assetMetadata.dam:pages` as alternatives for page-count filters, even when the prompt names a PDF or Word document, unless the current API schema guarantees only one indexed page-count field for that format. `Fewer than 10 pages` maps to `lte: 9`; avoid adding a lower bound unless the user gives one.

### Metadata Presence

Use `exists` for non-empty/populated fields. Use `not` around `exists` for missing/empty fields. "Have tags" maps to non-empty `assetMetadata.cq:tags`; "untagged", "no tags", "without tags", or "anything untagged" maps to `not` around `exists(assetMetadata.cq:tags)`; "tagged with X" and "tagged for X" map to tag resolution for X, not generic tag presence.

For "missing X or Y", "missing X or missing Y", or "does not have X or Y", use an `or` of `not exists` clauses for the mapped fields. For "missing X and Y", use separate required `not exists` clauses. Keep the default limit and mandatory projection.

For non-empty checks, include the checked field in `projectedFields.includes` in addition to the mandatory 9-field default set, and show the actual property value in the response so the user can verify why each asset matched.

For empty checks, do not require the field in `projectedFields.includes` unless the user also asks to display it; absence is the matching condition. The mandatory default set still applies.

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

Preserve useful result fields for display and post-processing: `assetId`, path, name, repository ID, format, title, description, tags, size, dimensions, dates, users, expiration, approval status, page counts, Scene7 status, requested analytics fields, and autogenerated metadata used for ranking.

## Zero Results

When the final OpenAPI asset search returns 0 results:

1. If the final body was structural-only, stop and report no matches under the explicit constraints.
2. Otherwise, read `/.ao/skills/discovery/references/retry_strategies.md`.
3. Follow the retry levels in order.
4. Announce each retry using that file's templates.
5. Stop as soon as a retry returns results.
6. Do not exceed four total retry requests. Count each changed `POST /adobe/assets/search?allowUnsafeSearch=true` retry body as one retry, across all retry levels.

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
