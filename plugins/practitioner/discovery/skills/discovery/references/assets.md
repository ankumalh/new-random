# AEM Assets Runtime Guide

`/.ao/skills/discovery/references/api_specs/assets_search.yaml` is the replaceable OpenAPI contract. This file is the concise asset runtime guide. Do not put local examples, legacy behavior notes, retry policy, or agent-only reasoning into the OpenAPI YAML.

Use this guide only after the request is classified as DAM asset search.

## Runtime Flow

1. Require an AEM author URL before any AEM API call.
2. Run Phase 2 tag resolution and, for assets only, custom-field resolution from `SKILL.md`.
3. Read this file, then read `/.ao/skills/discovery/references/api_specs/assets_search.yaml`.
4. Build the final request as `POST <author-url>/adobe/assets/search?allowUnsafeSearch=true` with a JSON body that follows the current OpenAPI schema. Always include `?allowUnsafeSearch=true` as a query parameter.
5. Apply post-processing for capabilities that are not native OpenAPI query clauses.
6. If the final asset search returns 0 results, read `/.ao/skills/discovery/references/retry_strategies.md` and follow its cascade exactly.

## Asset Intent

Use asset search for DAM assets, images, photos, videos, audio, PDFs, documents, files, folders under `/content/dam`, asset formats, asset metadata, asset status, asset analytics, asset URLs, or similar-asset requests.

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

## Tags And Custom Fields

- Use tag candidates only when the tag title fully covers the user phrase. Reject partial-cover or unsafe tag paths.
- Standard tags map to `assetMetadata.cq:tags`.
- If a resolved tag also matches a tag-type custom field, prefer standard tags first and keep custom tag-field routing as a retry alternative.
- Custom-field resolver output identifies fields, not values. Assign values only from clear nearby user terms or explicit `field=value` wording.
- Do not create a metadata filter when the field or value is ambiguous.
- Do not reuse the same value term across multiple custom fields.
- Remove tag phrases and custom field-identifying words from general fulltext.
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

Default result projection for asset search:

- `assetId` must be available in results. The current spec always returns it; include it explicitly only if the spec allows top-level projected fields.
- Include name, path, title, format, created date, created by, modified date, modified by, and file size by default.
- In projectedFields.includes, field paths must start with `repositoryMetadata.` or `assetMetadata.` directly — never prefix with `metadata.`. The default set is mandatory and must appear in every asset search request's `projectedFields.includes`, regardless of query type, filter operators (`term`, `exists`, `range`, etc.), or how many domain-specific fields are also needed. Never drop default fields to "make room" for other fields. The mandatory default set is: `repositoryMetadata.repo:name`, `repositoryMetadata.repo:path`, `assetMetadata.dc:title`, `repositoryMetadata.dc:format`, `repositoryMetadata.repo:createDate`, `repositoryMetadata.repo:createdBy`, `repositoryMetadata.repo:modifyDate`, `repositoryMetadata.repo:modifiedBy`, and `repositoryMetadata.repo:size`. Always start from this full set and append additional fields on top.
- Include every field used by a search filter in `projectedFields.includes` whenever the spec allows it, so the response can show the actual matched values. These are appended to the mandatory default set above — they do not replace any part of it. Exception: do not add `assetMetadata.cq:tags` to projectedFields unless the user explicitly asks to see or display tags in the results. Tags are resolved internally during Phase 2 and their raw IDs are not useful in result output.
- Add fields required by filters or presentation, such as format, size, dimensions, status, page count, analytics, or requested display fields. These are also appended to the mandatory default set.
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
- Similarity phrase: `match` with `mode: HYBRID`.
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


Normalize order to `ASC` or `DESC`. Default to `DESC` for latest, newest, largest, popular, or analytics popularity.

Only add a sort clause when the user explicitly requests ordering. Do not infer sort from filter types. Comparison filters such as "larger than", "smaller than", "fewer than", "before", or "after" create `range` clauses only, not `sort`.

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
6. Do not exceed seven total retries.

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
