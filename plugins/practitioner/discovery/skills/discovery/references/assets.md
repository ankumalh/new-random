# AEM Assets Runtime Guide

`references/api_specs/assets_search.yaml` is the replaceable OpenAPI contract. This file is the concise asset runtime guide. Do not put local examples, legacy behavior notes, retry policy, or agent-only reasoning into the OpenAPI YAML.

Use this guide only after the request is classified as DAM asset search.

## Runtime Flow

1. Require an AEM author URL before any AEM API call.
2. Run Phase 2 tag resolution and, for assets only, custom-field resolution from `SKILL.md`.
3. Read this file, then read `references/api_specs/assets_search.yaml`.
4. Build the final request as `POST <author-url>/adobe/assets/search?allowUnsafeSearch=true` with a JSON body that follows the current OpenAPI schema. Always include `?allowUnsafeSearch=true` as a query parameter.
5. Apply post-processing for capabilities that are not native OpenAPI query clauses.
6. If the final asset search returns 0 results, read `references/retry_strategies.md` and follow its cascade exactly.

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

Keep multi-word phrases intact. Treat independent concepts as AND. Treat explicit alternatives as OR within the relevant clause. Strip generic verbs, generic asset words, filter words, and routed file-type words from general text search.

Partition each term into exactly one main bucket: tag, custom-field identifier, custom-field value, structured filter, or text search. The default text search mode is `HYBRID` (see search modes below). The only intentional duplication is non-indexed custom-field values, which must also be copied into the text search clause.

## Tags And Custom Fields

- Use tag candidates only when the tag title fully covers the user phrase. Reject partial-cover or unsafe tag paths.
- Standard tags map to `assetMetadata.cq:tags`.
- If a resolved tag also matches a tag-type custom field, prefer standard tags first and keep custom tag-field routing as a retry alternative.
- Custom-field resolver output identifies fields, not values. Assign values only from clear nearby user terms or explicit `field=value` wording.
- Do not create a metadata filter when the field or value is ambiguous.
- Do not reuse the same value term across multiple custom fields.
- Remove tag phrases and custom field-identifying words from general fulltext.
- Indexed custom fields (`searchIndexed: true`) route their value to `FULLTEXT` only.
- Non-indexed custom fields (`searchIndexed: false`) route their value to both `FULLTEXT` and an exact OpenAPI `term` filter.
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
- `projectedFields.includes`: use the default result projection below for normal asset search; add explicit field restrictions, metadata discovery fields, non-empty metadata fields whose values must be shown, and fields needed for post-processing.

Default result projection for asset search:

- `assetId` must be available in results. The current spec always returns it; include it explicitly only if the spec allows top-level projected fields.
- Include name, path, title, created date, created by, modified date, and modified by by default.
- In projectedFields.includes, field paths must start with `repositoryMetadata.` or `assetMetadata.` directly — never prefix with `metadata.`. The default set is: `repositoryMetadata.repo:name`, `repositoryMetadata.repo:path`, `assetMetadata.dc:title`, `repositoryMetadata.repo:createDate`, `repositoryMetadata.repo:createdBy`, `repositoryMetadata.repo:modifyDate`, and `repositoryMetadata.repo:modifiedBy`.
- Include every field used by a search filter in `projectedFields.includes` whenever the spec allows it, so the response can show the actual matched values.
- Add fields required by filters or presentation, such as format, size, dimensions, status, page count, analytics, or requested display fields.
- If the user explicitly asks to return only/just specific fields, honor that restriction while preserving any fields required to explain matches correctly.

Clause limits from the current spec:

- Top-level `query`: max 5 items.
- `and` / `or`: max 5 items.
- `not`: exactly 1 child.
- `term`: one field per clause, up to 20 values for that field.

Nest/chunk clauses recursively when a query would exceed these limits.

Search modes:

- **Default for asset text search → `HYBRID`**. `HYBRID` performs keyword-based search AND incorporates semantic matching, combining both search types (lexical and semantic) so the platform can surface assets by conceptual similarity (e.g., "emerald color purse" matching green purses) as well as keyword match.
- **Identifier-heavy queries → `FULLTEXT`**. If the query was flagged as identifier-heavy in Phase 1 (contains SKUs, product codes, IDs with `-`, `_`, `:` delimiters), use `FULLTEXT`. Semantic search tokenizes at those delimiters and produces poor results for ID/number lookups.
- **Index-workaround values only (no unresolved user terms) → `FULLTEXT`**. If Phase 2 consumed ALL user terms into tags and custom fields and the text match contains only routed field values for the index workaround, use `FULLTEXT` — semantic matching on bare field values adds noise.
- Similarity phrase: `match` with `mode: HYBRID`.
- Exact metadata values: `term`.
- Numeric/date ranges: `range`.
- Non-empty metadata: `exists`.
- Empty/missing metadata: `not` around `exists`.

Combined semantic + lexical query: when Phase 2 produced non-indexed custom-field `term` filters, use an `or` to give both approaches an independent chance to surface results:

```json
{
  "or": [
    {"match": {"text": "<full user query terms>", "mode": "HYBRID"}},
    {"and": [
      {"match": {"text": "<unresolved terms + routed field values>", "mode": "FULLTEXT"}},
      {"term": {"assetMetadata.<custom-field>": ["<value>"]}}
    ]}
  ]
}
```

- Semantic leg (`HYBRID`): gets the full original user query before term consumption. Casts a wide net — surfaces assets by visual/conceptual similarity even when metadata is incomplete.
- Lexical leg (`FULLTEXT` + `term` filters): gets unresolved terms plus index-workaround values, combined with exact metadata `term` filters. Catches assets with precise metadata that the semantic model may not rank highly.

Place this `or` as a single top-level `query` item. Other query-wide constraints (tags, dates, paths, MIME types) remain as separate top-level items AND'd with it. If there are no non-indexed custom-field `term` filters (all fields were `searchIndexed: true`, or no custom fields matched), use a single `HYBRID` match directly — the `or` wrapper adds no value without a lexical leg.

When an `exists` clause is used because the user asked for a property to be non-empty or set, add that checked field to `projectedFields.includes` and surface its actual value in the results. Do not use projection for empty/missing checks unless another part of the request needs it.

Metadata intent mapping:

| User intent | Primary handling |
|---|---|
| property is not set, empty, blank, or missing | map field, then use `not` around `exists` |
| property is set, present, or non-empty | map field, then use `exists`; include the field in `projectedFields.includes` and show the value |
| property equals X | map field, then use exact `term`; route the value through fulltext too when the field is non-indexed |
| property equals X or Y | map field, then use one exact `term` with both values when they belong to the same field; use OR/chunking only when clause limits require it |
| show/include a property value without filtering on it | add the field to display fields; include it in `projectedFields.includes` when needed so the value is available in results |
| date property condition | map the date field, normalize the condition to an ISO `range`, and apply it as a metadata date filter |

## Field Mapping

### Core Fields

| Intent | OpenAPI field |
|---|---|
| tag | `assetMetadata.cq:tags` |
| format/MIME | `repositoryMetadata.dc:format` |
| author path/folder | `repositoryMetadata.repo:ancestors` |
| delivery path keyword | `assetMetadata.xcm:keywords` |
| asset ID | `assetId` |
| filename | `repositoryMetadata.repo:name` |
| created date | `repositoryMetadata.repo:createDate` |
| modified date | `repositoryMetadata.repo:modifyDate` |
| created by | `repositoryMetadata.repo:createdBy` |
| modified by | `repositoryMetadata.repo:modifiedBy` |
| file size | `repositoryMetadata.repo:size` |
| width | `assetMetadata.tiff:ImageWidth` |
| height | `assetMetadata.tiff:ImageLength` |
| expiration date | `assetMetadata.prism:expirationDate` |
| approval status on author | `assetMetadata.dam:status` |
| approval status on delivery | `assetMetadata.dam:assetStatus` |
| PDF pages | `assetMetadata.dam:numPages` |
| Word pages | `assetMetadata.dam:pages` |
| property exists / is non-empty | `{"exists": {"field": "assetMetadata.<field>"}}` |
| property is empty / does not exist | `{"not": [{"exists": {"field": "assetMetadata.<field>"}}]}` |

### Metadata Paths

| Input path | OpenAPI field |
|---|---|
| `jcr:content/metadata/<field>` | `assetMetadata.<field>` |
| `jcr:*` | `repositoryMetadata.<field>` |
| `repo:*` | `repositoryMetadata.<field>` |
| other namespaced metadata | `assetMetadata.<field>` |

### MIME Aliases

| User words | Mapping |
|---|---|
| image, photo, picture | `repositoryMetadata.dc:format` starts with `image/` |
| video | starts with `video/` |
| audio | starts with `audio/` |
| jpeg, jpg | `image/jpeg` |
| png | `image/png` |
| gif | `image/gif` |
| svg | `image/svg+xml` |
| webp | `image/webp` |
| tiff, tif | `image/tiff` |
| pdf | `application/pdf` |
| doc, docx, word | Word MIME values |
| xls, xlsx, excel | Excel MIME values |
| ppt, pptx, powerpoint | PowerPoint MIME values |
| txt, rtf, csv, xml, json, html, md, markdown | matching document MIME values |
| mp4, mov, avi, webm, mkv, wmv, flv, m4v, mpeg, mpg, 3gp | matching video MIME values |
| mp3, wav, aac, ogg, flac, m4a, wma, aiff | matching audio MIME values |
| psd, ai, indd, premiere, after effects, xd | matching Adobe creative format values |
| zip, rar, 7z, tar, tgz, jar, gz | matching archive MIME values |
| ttf, otf, woff, woff2 | matching font MIME values |
| gltf, glb, obj, stl, fbx, usdz | matching 3D/CAD MIME values |

Use exact `term` filters for known MIME values. Use a `FULLTEXT` `startsWith` match on `repositoryMetadata.dc:format` for MIME categories.

### Status And Publish

| Intent | Mapping |
|---|---|
| approved | `assetMetadata.dam:status=approved` on author; `assetMetadata.dam:assetStatus=approved` on delivery |
| rejected | `assetMetadata.dam:status=rejected` |
| unapproved | not approved or missing status |
| no status | missing `assetMetadata.dam:status` |
| AEM published/replicated | `repositoryMetadata.aem:published` when available; legacy behavior used `cq:lastReplicated` and `cq:lastReplicationAction=Activate` |
| Scene7/Dynamic Media Classic published | `assetMetadata.dam:scene7PublishTimeStamp` and `assetMetadata.dam:scene7FileStatus=PublishComplete` |
| Dynamic Media with OpenAPI approved | approval status plus last-modified date as approval-date proxy |

If the user says only "published", ask whether they mean AEM publish/replication or Dynamic Media publish unless prior context resolves it.

### Analytics

Analytics requires the runtime's analytics gate. If unavailable, say analytics filters cannot be applied.

| Intent | OpenAPI field |
|---|---|
| sites | `assetMetadata.dc:sites` |
| page views | `assetMetadata.dc:pageViews` |
| asset views | `assetMetadata.dc:assetViews` |
| asset clicks | `assetMetadata.dc:assetClicks` |
| click-through rate | `assetMetadata.dc:assetClickThroughRate` |

`min_*` maps to `gte`; `max_*` maps to `lte`. Analytics sorting supports `assetViews`, `pageViews`, `assetClicks`, and `assetClickThroughRate`. Regular sort takes precedence over analytics sort. Positive analytics filters infer descending sort when no sort is provided; negative filters infer ascending sort.

### Sort Fields

| User sort | OpenAPI field |
|---|---|
| created | `repositoryMetadata.repo:createDate` |
| modified | `repositoryMetadata.repo:modifyDate` |
| name | `repositoryMetadata.repo:name` |
| title | `assetMetadata.dc:title` |
| file size | `repositoryMetadata.repo:size` |
| width | `assetMetadata.tiff:ImageWidth` |
| height | `assetMetadata.tiff:ImageLength` |

Normalize order to `ASC` or `DESC`. Default to `DESC` for latest, newest, largest, popular, or analytics popularity.

## Special Handling

### Paths

Validate requested DAM paths when possible. If a path does not exist and similar paths are available, ask the user to choose instead of silently broadening the search. Search descendants under the requested folder.

### Dates

Use ISO 8601 date-time values. Support relative dates, explicit years, open-ended ranges, and metadata date fields. Keep publish dates separate from created, modified, and expiration dates.

For date-like metadata properties, map the field through the metadata path rules and use a `range` clause. Business phrasing such as "license is not expired" should map to the relevant end-date property, for example `licenseEndDate >= now`, when Phase 2 clearly resolves that field.

### Dimensions And File Size

Use `gt`, `gte`, `lt`, and `lte`. Convert file-size units to bytes. Treat exact file-size requests as a narrow range unless the user gives an exact byte value. Treat portrait/landscape as searchable concepts unless the user gives numeric dimensions.

### Page Count

Page count is post-processing, not a native OpenAPI query clause. Use `assetMetadata.dam:numPages` for PDFs and `assetMetadata.dam:pages` for Word documents. If a page-count filter has no explicit document type, default to document filtering. Fetch additional pages if post-processing drops results below the requested count.

### Metadata Presence

Use `exists` for non-empty/populated fields. Use `not` around `exists` for missing/empty fields. "Have tags" maps to non-empty `assetMetadata.cq:tags`; "tagged with X" maps to tag resolution.

For non-empty checks, include the checked field in `projectedFields.includes` and show the actual property value in the response so the user can verify why each asset matched.

For empty checks, do not require the field in `projectedFields.includes` unless the user also asks to display it; absence is the matching condition.

### Similarity Search

Detect "similar to", "more like this", and explicit reference DAM asset paths. Fetch reference metadata. Prefer `autogen:description` as the similarity phrase. If unavailable, use a 319 rendition signed URL and a vision-capable model to create a concise search phrase.

Build similarity as `HYBRID` match plus any remaining filters from the user's prompt. Request one extra result, remove the reference asset by normalized path or asset ID, and return the requested count.

### Per-Type Counts

Requests such as "3 images and 2 videos" are implemented after search. Query enough relevant results, retain `repositoryMetadata.dc:format`, de-duplicate by `assetId`, and rank/diversify to satisfy requested counts. Run targeted follow-up searches for missing requested types when appropriate.

### Cursor Pagination

For "show more", reuse the previous asset search body with the saved OpenAPI `cursor`. Do not reinterpret the query. Track `pagination.type = "cursor"`, the returned cursor, `more = bool(cursor)`, and total from `search_metadata.totalCount.total` when present.

## Result Presentation

Before listing results, summarize the executed search briefly: resolved tags, metadata assignments, text or semantic matches, structured filters, and post-processing. Then show concise markdown results with the fields most relevant to the user's request. Mention when more results are available.

Preserve useful result fields for display and post-processing: `assetId`, path, name, repository ID, format, title, description, tags, size, dimensions, dates, users, expiration, approval status, page counts, Scene7 status, requested analytics fields, and autogenerated metadata used for ranking.

## Zero Results

When the final OpenAPI asset search returns 0 results:

1. Stop.
2. Read `references/retry_strategies.md`.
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
- `FULLTEXT` and `HYBRID` match support
- metadata fields needed for post-processing
