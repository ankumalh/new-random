# AEM Assets Runtime Guide

`/.ao/skills/discovery/references/api_specs/assets_search.yaml` is the replaceable OpenAPI contract. This file is the concise asset runtime guide. Do not put local examples, legacy behavior notes, retry policy, or agent-only reasoning into the OpenAPI YAML.

Use this guide only after the request is classified as DAM asset search.

## Runtime Flow

1. Require an AEM author URL before any AEM API call.
2. Run Phase 2 tag/custom-field resolution from `SKILL.md` only when the request has an unresolved semantic theme, tag phrase, or custom-field label/value. For structural-only asset reports and audits, skip resolver calls.
3. Read this file, then read `/.ao/skills/discovery/references/api_specs/assets_search.yaml`.
4. Build and execute the final request as `POST <author-url>/adobe/assets/search?allowUnsafeSearch=true` with a JSON body that follows the current OpenAPI schema. Always include `?allowUnsafeSearch=true` as a query parameter. Do not detour into repo exploration or other skills after asset classification.
5. Apply post-processing for capabilities that are not native OpenAPI query clauses.
6. If the final asset search returns 0 results, read `/.ao/skills/discovery/references/retry_strategies.md` and follow its cascade exactly, capped at four total retry requests.

## Asset Intent

Use asset search for DAM assets, images, photos, videos, audio, PDFs, documents, files, folders under `/content/dam`, asset formats, asset metadata, asset status, asset analytics, asset URLs, or similar-asset requests.

Asset search also covers asset reports and operational questions: counts, inventories, audits, exports, summaries, dashboards, recommendations, shortlists, comparisons, compliance checks, readiness checks, taxonomy or naming hygiene, lifecycle/provenance reviews, Dynamic Media delivery checks, usage/performance reports, and metadata completeness checks. Treat these as requests to build a focused OpenAPI asset search body, not as requests for a different skill.

Default search scope is `/content/dam` when the user does not provide a narrower path.

## Query Interpretation

Extract the request into:

- `theme`: semantic subject or visual/business concept.
- `searchString`: exact keyword text.
- `resolved_tags`: tag IDs from Phase 2.
- `custom_fields`: `(field_path, value, searchIndexed, metaType)` assignments inferred from Phase 2 custom-field matches.
- `asset_filters`: MIME, path, dates, size, dimensions, status, publish target, users, filename, metadata presence, analytics, sort, limit, and cursor.
- `display_fields`: extra metadata to show.
- `projected_fields`: response restriction only when the user explicitly asks for only/just specific fields.

Keep multi-word phrases intact. Treat independent concepts as AND. Treat explicit alternatives as OR within the relevant clause. Strip generic verbs, generic asset words, filter words, and routed file-type words from general semantic search. For natural-language lookups that mention a filename-like token, follow the filename-like asset handling below before assigning the token to a structured filename filter.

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
- Custom-field resolver output identifies fields, not values. Assign values only from clear nearby user terms or explicit `field=value` wording.
- Do not create a metadata filter when the field or value is ambiguous.
- Do not reuse the same value term across multiple custom fields.
- Remove tag phrases and custom field-identifying words from general fulltext.
- Do not turn DAM folder/path segments into tags, custom-field values, or semantic text. Once a word or phrase is consumed by an ancestor/path constraint, do not also use it as a tag, metadata value, or unfielded match unless the user separately asks for that tag or text.
- Indexed custom fields (`searchIndexed: true`) route their value to an exact OpenAPI `term` filter only. Do not also copy the value into unfielded `FULLTEXT`.
- Non-indexed custom fields (`searchIndexed: false`) route their value to both an exact OpenAPI `term` filter and a `FULLTEXT` companion match. Keep the `term` filter as a required structured constraint; the `FULLTEXT` copy is an index workaround, not a replacement or optional OR leg.
- Do not copy tag IDs into fulltext.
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

Use `limit: 20` by default for all asset searches, including count, report, inventory, audit, dashboard, export, and summary requests. Do not reduce the limit to 1 for "how many" or "count" requests; the API response metadata can provide totals while the result page remains useful. Do not increase the limit to 50 or more unless the user explicitly asks for that many results.

Final body preflight checklist:

- Endpoint is `POST /adobe/assets/search?allowUnsafeSearch=true`.
- `query` is a non-empty list. Accumulate all requested structural filters; do not let a path/folder clause replace status, MIME, date, metadata, or display intent.
- Use no unfielded `match` unless non-empty semantic/theme text remains after routing structural terms.
- `limit` is `20` by default for count/report/audit/list requests.
- `projectedFields.includes` starts with the full mandatory default set below.
- `sort` appears only for explicit ordering intent; `facets` appears only for requested breakdowns.
- Status or approval overview/breakdown/report requests should add a category facet on `assetMetadata.dam:status`; ordinary count requests do not need facets.

Default result projection for asset search:

- `assetId` must be available in results. The current spec always returns it; include it explicitly only if the spec allows top-level projected fields.
- Include name, path, title, format, created date, created by, modified date, modified by, and file size by default.
- In projectedFields.includes, field paths must start with `repositoryMetadata.` or `assetMetadata.` directly — never prefix with `metadata.`. The default set is mandatory and must appear in every asset search request's `projectedFields.includes`, regardless of query type, filter operators (`term`, `exists`, `range`, etc.), or how many domain-specific fields are also needed. Never drop default fields to "make room" for other fields. The mandatory default set is: `repositoryMetadata.repo:name`, `repositoryMetadata.repo:path`, `assetMetadata.dc:title`, `repositoryMetadata.dc:format`, `repositoryMetadata.repo:createDate`, `repositoryMetadata.repo:createdBy`, `repositoryMetadata.repo:modifyDate`, `repositoryMetadata.repo:modifiedBy`, and `repositoryMetadata.repo:size`. Always start from this full set and append additional fields on top.
- Append fields needed for visible result explanation, reports, requested display columns, sort fields not already defaulted, and non-structural filter values that should be shown to the user. These are appended to the mandatory default set above and do not replace any part of it. Approval/status filters and status reports should append `assetMetadata.dam:status` so the response can show why each asset matched.
- Do not append projection fields solely because they were used for structural routing or internal matching. Do not project ancestor/path-scope fields. Do not project raw tag IDs (`assetMetadata.cq:tags`) unless the user explicitly asks to show tags. Do not project fields used only inside missing/empty checks unless the field is separately requested for display.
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
| lifecycle / retired status         | `assetMetadata.lifecycleStatus`                             |
| brand compliance status            | `assetMetadata.brandComplianceStatus`                       |
| brand color status                 | `assetMetadata.brandColorStatus`                            |
| usage rights status                | `assetMetadata.usageRightsStatus`                           |
| visual consistency status          | `assetMetadata.visualConsistencyStatus`                     |
| filename compliance status         | `assetMetadata.filenameComplianceStatus`                    |
| integrity / corruption status      | `assetMetadata.integrityStatus`                             |
| Dynamic Media URL status           | `assetMetadata.dynamicMediaUrlStatus`                       |
| reviewer comments                  | `assetMetadata.reviewerComments`                            |
| campaign marker                    | `assetMetadata.campaignTag`                                 |
| property exists / is non-empty     | `{"exists": {"field": "assetMetadata.<field>"}}`            |
| property is empty / does not exist | `{"not": [{"exists": {"field": "assetMetadata.<field>"}}]}` |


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

For approval wording, use `assetMetadata.dam:status` by default, including phrases such as "approved for delivery", unless the user explicitly asks for delivery-tier asset status.

For "published assets" where the user clearly means AEM publish/replication, use `exists` on `repositoryMetadata.aem:published`; for published-date requests use a `range` on `repositoryMetadata.aem:published`, include that field in projection, and sort on it only when the user asks for newest/latest/oldest published assets.

Keep publish mappings grouped. Scene7/Dynamic Media Classic published is one `and` group containing both `assetMetadata.dam:scene7FileStatus=PublishComplete` and any `assetMetadata.dam:scene7PublishTimeStamp` date range. Dynamic Media published, unspecified type, is an `or` of the Scene7 group and the Dynamic Media with OpenAPI approved group; do not add `exists(scene7PublishTimeStamp)` unless the user asks for timestamp presence.

For Dynamic Media sync status or delivery readiness checks, gate results with `assetMetadata.dam:scene7FileStatus=PublishComplete`. Do not use Dynamic Media with OpenAPI approval as the sync/readiness signal, and do not invent custom sync-status metadata.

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

When the user asks to see usage, popularity, performance, view count, reuse, downloads, or frequency without a numeric threshold, treat that as a display/reporting field request rather than an unavailable analytics filter. Add the closest known field such as `assetMetadata.dc:assetViews`, `assetMetadata.downloadCount`, or `assetMetadata.referenceCount` to `projectedFields.includes`; only add `range` clauses for explicit numeric conditions.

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


Normalize order to `ASC` or `DESC`. Default to `DESC` for latest, newest, recent, recently uploaded, recently modified, largest, popular, or analytics popularity.

Only add a sort clause when the user requests ordering or recency-based result presentation, such as latest, newest, recent, recently uploaded, recently modified, or handoff/review lists ordered by freshness. Do not infer sort from filter types alone. Comparison filters such as "larger than", "smaller than", "fewer than", "before", or "after" create `range` clauses only, not `sort`.

## Special Handling

### Paths

Validate requested DAM paths when possible. If a path does not exist and similar paths are available, ask the user to choose instead of silently broadening the search. Search descendants under the requested folder.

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

### Dimensions And File Size

Use strict `gt`/`lt` for natural-language comparisons such as `larger than`, `smaller than`, `taller than`, `wider than`, and `shorter than`. Use inclusive `gte`/`lte` for `at least`, `at most`, `between X and Y`, `up to`, and `no more than`. Example: "larger than 2800px" → `gt: 2800`; "smaller than 3000px" → `lt: 3000`; "between 2800px and 3000px" → `gte: 2800, lte: 3000`. Convert file-size units to bytes. Treat exact file-size requests as a narrow range unless the user gives an exact byte value. Treat portrait/landscape as searchable concepts unless the user gives numeric dimensions.

### Page Count

Use both `assetMetadata.dam:numPages` and `assetMetadata.dam:pages` as alternatives for page-count filters, even when the prompt names a PDF or Word document, unless the current API schema guarantees only one indexed page-count field for that format. `Fewer than 10 pages` maps to `lte: 9`; avoid adding a lower bound unless the user gives one.

### Metadata Presence

Use `exists` for non-empty/populated fields. Use `not` around `exists` for missing/empty fields. "Have tags" maps to non-empty `assetMetadata.cq:tags`; "tagged with X" maps to tag resolution.

For non-empty checks, include the checked field in `projectedFields.includes` in addition to the mandatory 9-field default set, and show the actual property value in the response so the user can verify why each asset matched.

For empty checks, do not require the field in `projectedFields.includes` unless the user also asks to display it; absence is the matching condition. The mandatory default set still applies.

For exact custom metadata value lookups, use the primary resolved field only. For non-empty checks where aliases are discovered, OR all known aliases, append each checked field to the mandatory default set in `projectedFields.includes`, and show whichever value matched.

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

1. Stop.
2. Read `/.ao/skills/discovery/references/retry_strategies.md`.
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
