# AEM Assets Runtime Guide

`/.ao/skills/discovery/references/api_specs/assets_search.yaml` is the replaceable OpenAPI contract. This file is the concise asset runtime guide. Do not put local examples, legacy behavior notes, retry policy, or agent-only reasoning into the OpenAPI YAML.

Use this guide only after the request is classified as DAM asset search.

## Runtime Flow

1. Require an AEM author URL before any AEM API call. If the selected author is only a host, normalize it to `https://<author-host>` before composing resolver commands or API request paths.
1a. If the current user turn is a follow-up scoped to already-shown results (filter, group, sort, subset, summary, or a question about shown data), do not execute a new search or Phase 2 setup calls; answer by post-processing the preserved result set.
2. Run the Phase 2 metadata resolver script from `SKILL.md` for every asset request. The script performs tag search, custom schema metadata lookup, and searchable properties lookup internally. Even structural-only reports and audits need this setup so tenant-defined metadata labels can be resolved before final body construction.
3. Read this file, then read `/.ao/skills/discovery/references/api_specs/assets_search.yaml`.
4. Build and execute the final request as `POST https://<author-host>/adobe/assets/search?allowUnsafeSearch=true` with a JSON body that follows the current OpenAPI schema. Always include `?allowUnsafeSearch=true` as a query parameter. Do not detour into repo exploration or other skills after asset classification.
5. Filters beat post-processing. Every user condition that a query clause can express — including `term` filters on Phase 2 resolved fields — must go into the query body. Never fetch broader results and apply the condition yourself with code or by reading returned fields. Use post-processing only as a backup for capabilities no query clause can express.
6. Do not silently thin, re-rank, or subjectively filter the final search results after the API returns them. The final query body owns matching; presentation should show the full returned page unless the user requested fewer results or this guide explicitly defines post-processing such as de-duplication, per-type quotas, or removing a reference asset from similarity results.
7. If the final asset search returns 0 results, first decide whether the request was structural-only. For structural-only searches, stop and report no matches under the explicit constraints. Otherwise read `/.ao/skills/discovery/references/retry_strategies.md` and execute its cascade exactly, capped at seven total retry requests. These retry searches are read-only continuations of the user's original asset search; do not ask for permission before running them.

## Asset Intent

Use asset search for DAM assets, images, photos, videos, audio, PDFs, documents, files, folders under `/content/dam`, asset formats, asset metadata, asset status, asset analytics, asset URLs, or similar-asset requests.

Asset search also covers asset reports and operational questions: counts, inventories, audits, exports, summaries, dashboards, recommendations, shortlists, comparisons, compliance checks, readiness checks, taxonomy or naming hygiene, lifecycle/provenance reviews, Dynamic Media delivery checks, usage/performance reports, and metadata completeness checks. Treat these as requests to build a focused OpenAPI asset search body, not as requests for a different skill.

Default search scope is DAM assets under `/content/dam` when the user does not provide a narrower path, so include `repositoryMetadata.repo:ancestors=/content/dam` in the final request. Folder samples, path probes, and discovered result paths may confirm ambiguity, but they may not replace an explicit user path or narrow the default ancestor to a discovered child folder.

## Query Interpretation

Extract the request into:

- `theme`: semantic subject or visual/business concept.
- `searchString`: exact keyword text.
- `resolved_tags`: tag IDs from Phase 2.
- `custom_fields`: `(field_path, value, searchIndexed, metaType)` assignments inferred from Phase 2 custom-field matches.
- `asset_filters`: MIME, path, dates, size, dimensions, status, publish target, users, filename, metadata presence, analytics, sort, limit, and cursor.
- `display_fields`: extra metadata to show.
- `projected_fields`: response restriction only when the user explicitly asks for only/just specific fields.

Build semantic text from the user's surviving content terms after routing paths, status, MIME/media words, dates, sizes, dimensions, and display/reporting words to structured handling. Treat independent concepts as AND and explicit alternatives as OR within the relevant clause. Do not invent synonyms, hidden domain terms, unstated action verbs, or tag/custom-field values. Copy surviving words into the text exactly as the user wrote them — keep their singular/plural form and spelling. Preserve concrete action verbs inside visual phrases. The Phase 2 resolver script returns a setup-only `cleanedQuery`; it is broader than the final `HYBRID` text and may carry business/metadata labels and their values. Do not reuse `cleanedQuery` as the final text; build the final text with the rules in this file. If the resolver uses a generic setup-only fallback such as `status` because no specific term survives, do not reuse that fallback in the final search body. For filename-like tokens, follow the filename-like asset handling below before assigning them to a structured filename filter.

For creative or visual discovery, keep `HYBRID` text concise and concrete.

KEEP in the text:

- subject, action, object/place.
- named campaign/product/theme.
- title nouns: campaign, report, policy, brief. When a title noun directly follows any surviving name or modifier, keep the whole phrase including the noun. The modifier does not need to be a proper noun — a season, descriptor, or product word counts: "the Spring Fling campaign" stays `Spring Fling campaign`; "the holiday campaign" stays `holiday campaign`. Never keep a bare title noun with no surviving modifier.
- style adjectives that describe what the asset looks like, when they are the primary distinguishing style or directly modify the surviving scene.
- asset-form words such as logo, icon, banner, packaging, and label. These are content, not format — never map them to a MIME filter.

DROP — never into text, never into filters:

- request filler and broad quality/business-context words.
- secondary atmosphere words when a concrete subject/action/place phrase already carries the intent.
- quality adjectives that only praise technical quality (print-ready, crisp, pristine). They become a width/height filter only when the user gives a numeric threshold.
- event/process nouns: launch, rollout, kickoff, redesign. They say when or why the asset is needed, not what it shows. Always drop the event noun itself; keep only an attached name: "<Name> rollout" keeps `<Name>`; "last quarter's rollout" keeps only the date filter. This drop rule never applies to the title nouns listed in KEEP — those stay with their modifier.
- shape and orientation words such as square, landscape, or portrait when the user gives numeric width or height values — no text match, no tag, no extra clause.
- path-only folder terms, unless they are the main distinguishing concept.

MEDIA NOUNS: generic media nouns such as asset, image, photo, picture, shot, video, and document are format intent. Route them to the format filter and remove them from the text, even when only a single adjective or modifier remains as the text.

Only route a term to `asset_filters.path` when the user supplies an explicit `/content/dam/...` path or clear folder/location wording such as "in the X folder", "under X", "inside X", or "from X folder". Theme phrases such as "artistic images", "stock photos", or named campaigns/products stay semantic unless the user makes them a folder/location constraint.

For pure path-scoped operational requests such as counts, inventories, status reports, metadata audits, usage reports, or folder summaries, treat folder/campaign/brand/product words as scope context only when the same words appear in the `repositoryMetadata.repo:ancestors` path. If a named campaign/product/theme does not appear in the folder path, it is content intent: keep it for Phase 2 resolution or as concise `HYBRID` text, even in status, sync, readiness, audit, or report requests. Do not add a duplicate tag, custom-field filter, raw tag projection, or unfielded match for the same phrase unless the user separately asks to match content, require a tag, or filter a named property value. For discovery, recommendation, shortlist, candidate selection, creative choice, ordinary listing, latest/single-result requests, or published/readiness summaries about a named campaign/product/theme, keep the named concept for Phase 2 resolution. If Phase 2 returns a safe full-cover tag for that named concept, use the tag filter; otherwise keep it as concise `HYBRID` text when it adds content intent beyond folder scope.

Partition each meaningful phrase into exactly one main bucket: tag, custom-field identifier, custom-field value, structured filter, or text search. The default text search mode is `HYBRID` (see search modes below).
Do not split a phrase merely because one word in it matches a tag. A tag, custom field, or structured filter consumes the whole phrase only when it covers the whole phrase; otherwise the phrase remains available for text search after other independent structured words are routed.

Before building the final body, make a routing ledger for every surviving user phrase and assign each phrase to exactly one main bucket. Build unfielded `match.text` only from phrases in the `text search` bucket. If a phrase was consumed by a tag, custom-field mapping, path, MIME/media, status, date, size, dimension, filename, or other structured filter, it must not appear in `match.text`. The only intentional duplication is non-indexed custom-field values, which must also be copied into the text search clause.

Do not create a `match` clause when the remaining text is empty after routing paths, status words, MIME/media words, date/size/dimension constraints, and generic reporting words. Structural-only requests should have only structured clauses such as `term`, `range`, `exists`, `not`, `or`, `sort`, `facets`, and projection.

Structural-only examples include:

- "count assets in this folder" -> ancestor `term`, no text `match`.
- "approved assets" -> `assetMetadata.dam:assetStatus=approved`, no text `match`.
- "recent uploads" or "latest assets" -> created-date sort, no text `match` unless another real theme remains.
- "metadata completeness report" -> known metadata `exists` or `not` clauses plus projection, no text `match`.

## Tags And Custom Fields

A **label** is a metadata property the user names: a status, lifecycle stage, rights/compliance flag, quality flag, count, score, or category. A **value** is what the user wants that property to be. A value can be an adjective ("archived"), a noun naming a condition or problem ("conflict", "infringement"), a question ("is this archived?"), or a negation ("not reviewed"). All of these are value conditions, not display requests.

**Projection is not a filter.** Adding a field to `projectedFields` only shows its value; it never restricts results. When the user's wording is a condition on a property — a value, a negation (un-, non-, no, not), a judgment (weird, bad, wrong, broken), a problem noun, or a readiness/health state — add the matching query clause (`term`, `range`, `exists`, or `not`). Projecting a field with no query clause is correct only when the user asks purely to see, show, or include it with no condition attached.

**Label matching is semantic; the value is literal.** The user does not need to name a resolved field exactly — choose the field whose label or description means the same thing as the user's wording about that property (a complaint or judgment about a property can match a field labeled "<property> Status" or "<property> Compliance Status"). The value is different: it must be taken from the user's own words, normalized per the value rule, never invented or semantically substituted. When the user's wording supplies a condition word for a semantically matched field, the `term` clause is mandatory — a semantic label match is never a reason to skip the filter and inspect results manually.

- Use tag candidates only when the tag title and normalized tag path together cover the whole user phrase. Title-only coverage is sufficient when the title already covers the phrase, but title is not the only evidence: namespace and path segments also count.
  For example, a tag candidate `Products` with path `brand:categories/products` can cover the phrase `brand products`, and a tag candidate `Solar` with path `brand:solutions/solar-panels` can cover the phrase `brand solar panels`.
  If coverage is partial, do not emit the tag filter; keep the whole phrase as concise `HYBRID` text when it still carries content intent, otherwise drop it. Standard tags map to `assetMetadata.cq:tags`; prefer them over tag-type custom fields.
- Use a tag filter when Phase 2 returns a safe full-cover tag for the requested phrase-level concept, including direct "tagged with X" wording. A folder/path ancestor does not substitute for a safe resolved tag when the user's prose names a campaign, product, policy, report, or theme as the object of discovery, selection, recommendation, latest, published, or readiness work.
  If no safe tag is found, do not substitute generic tag presence; keep X as concise `HYBRID` text, or drop it when X is only folder scope.
- Do not mix a partial tag with leftover text from the same phrase. For example, for `workers installing equipment in warehouse`, do not apply a `warehouse` tag and leave `workers installing equipment` as the text unless the user separately asked for the `warehouse` tag as an independent concept. Use one full-cover tag for the whole scene if available; otherwise keep the scene phrase as `HYBRID` text.
- Project `assetMetadata.cq:tags` only for positive tag display/verification requests. Do not project raw tags for tag counts, broad tagging audits, organization checks, or unresolved "tagged for X" phrasing unless the user asks to show/list/inspect tag values.
- Keep named governance, policy, report, campaign, product, or creative titles in Phase 2 when unresolved. Never synthesize tenant tag IDs. If no safe full-cover tag is discovered, keep the title as concise `HYBRID` text or use known structural filters.

### Resolved Custom Fields: Filter Or Project

When Phase 2 resolves a field that matches the user's requested label, pick exactly one row:

| User's wording about that label | Query clause | Project the field? |
|---|---|---|
| gives or implies a value | exact `term` with that value | yes |
| asks whether it is set / populated | `exists` | yes |
| says it is missing / empty / not set | `not` + `exists` | no |
| only asks to see / show / include it | none | yes |

- **Hard rule:** if a value is present, the `term` clause is mandatory. Projecting the field without filtering, using `exists` instead of the value, raising `limit`, adding a sort to inspect values manually, or fetching unfiltered results and checking the condition yourself with code are all wrong answers to a value condition.
- **Check questions:** "is/are X <value>?", "check whether/for <value> Y", and "any <value> items?" are value conditions, not display requests. Answer them by running the search with the value `term`: non-empty results mean yes and list the matches; 0 results mean no. Do not answer a check question by retrieving unfiltered results and reading the field.
- **One clause per value:** the value becomes exactly one `term` clause on the chosen field. Do not OR it with `exists`/`not exists` branches on the same field and do not add a presence check alongside it unless the user separately asks about unset values.
- **Value rule:** the user's word itself is the value. Normalize it to a stored-token form: lowercase, base/singular form, hyphens joining a multi-word value. If the label is numeric (a count, score, or size), the value is an unquoted JSON number — `0`, not `"0"`. Absence or negation on a numeric field is the number `0`. The hook does not return allowed values, so never drop the filter because the user did not quote an exact stored value — pick the closest token; Level 1 retry corrects it on 0 results (see `retry_strategies.md`).
- **Field choice:** when more than one resolved field could store the value, choose the field whose label or description describes the kind of value the user gave. If no resolved field plausibly stores it, keep the value as concise `HYBRID` text instead of guessing a field.

Guardrails:

- Do not turn a bare natural campaign, product, program, policy, or creative title into an exact custom-field filter solely because a generic field was discovered; bare named titles follow the tag rules above.
- Treat an explicit property-value relationship differently from a bare title. When the user's wording identifies a property or category label and associates a value with it, preserve both in the Phase 2 resolver query. If the resolver returns a safe field match for that label, route the associated value through the custom-field rules above. If both a tag and custom field are candidates for the same phrase, choose the interpretation supported by the user's wording; do not apply both unless the user stated two independent constraints.
- Resolver-discovered fields are candidates, not required filters. Do not add `exists(<field>)` from broad labels such as campaign, brand, compliance, governance, or report unless the user asks for that field to be present, populated, or displayed.
- Do not create a metadata filter when the field or value is ambiguous, and do not reuse the same value term across multiple custom fields.
- Remove routed tag phrases and custom field-identifying words from general fulltext.
- Do not turn DAM folder/path segments into tags, custom-field values, or semantic text. Once a word or phrase is consumed by an ancestor/path constraint, do not also use it as a tag, metadata value, or unfielded match unless the user separately asks for that tag or text.
- If tag/custom-field discovery returns no safe candidates or fails but the request has enough known structural filters to build a valid asset search, continue to the final OpenAPI search with those structured filters.
- Indexed custom fields route values to exact `term` filters only. Non-indexed custom fields route values to both exact `term` and a `FULLTEXT` companion match; the `term` remains required.
- Do not copy tag IDs into fulltext and do not use fielded `FULLTEXT` on `assetMetadata.cq:tags` as a fallback for unresolved tags.
- Audit, compliance, readiness, governance, usage, campaign, and similar business metadata are tenant-defined unless the OpenAPI spec exposes a standard field. Do not hardcode `assetMetadata.<customField>` names or controlled values for these use cases. Use Phase 2 custom-field resolver output to identify the corresponding field, then apply the generic metadata intent mapping below. If no safe matching field is resolved, keep the phrase as concise `HYBRID` text or ask for the metadata field name when a structured audit/filter is required.
- Status-like business words are not automatically standard repository status. Preserve user-named business labels in the resolver query and map them only through a safe Phase 2 custom-field match or a standard field documented in the OpenAPI spec.

Use the same primary intent mapping for indexed and non-indexed metadata fields. If the API rejects an unsafe non-indexed query, times out, or returns 0 results, use the normal zero-result retry flow instead of inventing a separate path.

## OpenAPI Construction

Use `assets_search.yaml` for the current schema. Common request fields are:

- `query`: required list of composite clauses, AND-combined.
- `limit`: page size, default 10, clamp to the API range.
- `cursor`: continuation cursor from the previous OpenAPI response.
- `sort`: list of `{ "field": "...", "order": "ASC|DESC" }`.
- `facets`: category counts when requested.
- `projectedFields.includes`: use the minimal count projection for simple count-only requests; otherwise start with DEFAULT-9 (see Projection Rules below), then append fields per the projection table.

Decide count requests by what the answer looks like, not by keywords. Use the count-only shape — `limit: 1`, `projectedFields.includes` = `["repositoryMetadata.repo:path"]`, total from `search_metadata.totalCount` — only when the user wants a single bare number and nothing else. If the user wants to see, find, or list assets — even worded as a question ("any X?") or with the word "count" — it is a list: keep the matching filter, DEFAULT-9, and `limit: 10`.

- The answer is a count split across the values of a label → breakdown report: `limit: 10`, DEFAULT-9 plus that field in projection. For category breakdowns such as file format, also add a CATEGORY facet on that field when the schema supports it. Approval-status groupings are the exception — project `assetMetadata.dam:assetStatus` and list the results, no facet.

Use `limit: 10` by default for reports, inventories, audits, dashboards, exports, summaries, listings, and breakdowns that need visible result fields. Words such as "all" or "all matching" describe the match intent, not a larger first page; keep `limit: 10` and use cursor pagination unless the user gives a number. Do not increase the limit unless the user explicitly asks for more results.

Final body preflight checklist:

- Endpoint is `POST /adobe/assets/search?allowUnsafeSearch=true`.
- `query` is a non-empty list. Accumulate all requested structural filters; do not let a path/folder clause replace status, MIME, date, metadata, or display intent.
- Use no unfielded `match` unless non-empty semantic/theme text remains after routing structural terms, and build `match.text` only from phrases left in the `text search` bucket.
- `limit` is `1` for simple count-only requests and `10` by default for report/audit/list/breakdown requests.
- `projectedFields.includes` is `["repositoryMetadata.repo:path"]` for simple count-only requests; otherwise it starts with DEFAULT-9 (see Projection Rules below).
- `sort` appears only for explicit ordering intent; `facets` appears for requested breakdowns by a named category such as file format, not for approval status.
- Status or approval overview/report/breakdown requests project `assetMetadata.dam:assetStatus` and list the matching results (`limit: 10`, DEFAULT-9 plus the status field); do not add a status facet. If the user asks only for a single total under an explicit status filter, keep the simple count-only shape and do not project the status field.
- Generic summaries, inventories, readiness reports, compliance reports, and metadata audits do not imply file-format, status, tag, or compliance facets. Add a facet only when the user asks for a breakdown/counts by that category.
- Before the final body and before each retry, inventory the user's explicit constraints. Path, status, MIME/media, date, size, dimensions, missing/exists, resolved custom metadata, Dynamic Media, filename, analytics, and display requirements must all survive unless the user asked only to display that property or retry policy explicitly permits relaxing an inferred tag/custom-field filter.
- If the final body is structural-only, do not broaden it on 0 results. Path plus status, path plus missing/exists, path plus MIME/date/sort, resolved custom metadata, Dynamic Media, filename, sort, projection, and exact metadata checks are terminal structural searches.
- Once the final body is valid, later 0-result or permission responses must not change explicit path, status, MIME/media, date, missing/exists, resolved custom metadata, Dynamic Media, filename, sort, facet, default projection, or limit constraints. Do not replace exact paths with parent folders, localized child folders, or path fulltext, and do not add an ancestor from a probe result when the user did not provide a path/folder constraint.
- Reject and rebuild any final body that contains an empty `match.text`, rewrites an explicit DAM path, introduces an ancestor from discovery/probe output, drops an explicit media filter, changes a default/report limit without user instruction, puts a requested known status or resolved custom metadata/missing condition only in projection, leaves a routed tag/custom-field/structured-filter phrase inside `match.text`, uses a tag filter whose title/path evidence does not fully cover the original user phrase, or combines a partial tag with leftover text from the same phrase.

### Projection Rules

`assetId` must be available in results. The current spec always returns it; include it explicitly only if the spec allows top-level projected fields. In `projectedFields.includes`, field paths must start with `repositoryMetadata.` or `assetMetadata.` directly — never prefix with `metadata.`.

DEFAULT-9 = `repositoryMetadata.repo:name`, `repositoryMetadata.repo:path`, `assetMetadata.dc:title`, `repositoryMetadata.dc:format`, `repositoryMetadata.repo:createDate`, `repositoryMetadata.repo:createdBy`, `repositoryMetadata.repo:modifyDate`, `repositoryMetadata.repo:modifiedBy`, `repositoryMetadata.repo:size`.

Every search starts from one of the first two rows; the remaining rows say what to append on top. Fields are only ever appended, never removed.

| Case | `projectedFields.includes` |
|---|---|
| simple count-only request (the answer is one total number) | `repositoryMetadata.repo:path` only |
| every other search | DEFAULT-9 |
| user names a field and asks to see it (show, include, report, compare — no value condition); applies to analytics metrics, publish timestamps, and resolved custom fields | append that field, with no query clause for it |
| sort field not already in DEFAULT-9 | append the sort field |
| field filtered with a positive clause (`term` value or `exists`) whose value explains the match | append that field |
| field appears only inside a `not` / missing check (top-level or nested in `or`/`and`) | append nothing — it is empty in every result |
| missing-checked field is itself one of DEFAULT-9 | keep it — DEFAULT-9 is never trimmed |
| broad metadata audit / summary with no named fields | DEFAULT-9 exactly, nothing extra |

- Append only fields the user named or that a clause/sort uses. Never invent projections: generic "what's the metadata" / inventory requests stay at DEFAULT-9, and media words (image, photo, video) are format filters — they never add width, height, or description.
- Never append ancestor/path-scope fields, raw tags, or resolver-discovered fields the user did not ask to see, even when they appear in filters.
- Project `assetMetadata.cq:tags` only when the user asks to show/list/include tags, inspect tag values, or verify non-empty tag presence. Broad tagging, taxonomy, organization-check, missing-tag, or count-only wording does not by itself request raw tag IDs.
- Discovery/sample projections from metadata-value correction retries must not become the final result projection. Rebuild the final projection from DEFAULT-9 plus appended fields.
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

Label-to-field precedence: if the user's label has a row in the Core Fields table below, use that mapping. Phase 2 resolver candidates are only for labels with no Core Fields row — a resolver match never overrides a Core Fields mapping for the same plain meaning, even when the resolved field's label looks like an exact match for the user's word.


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
| width                              | `repositoryMetadata.tiff:imageWidth`                        |
| height                             | `repositoryMetadata.tiff:imageLength`                       |
| expiration date                    | `assetMetadata.prism:expirationDate`                        |
| approval status                    | `assetMetadata.dam:assetStatus`                             |
| PDF pages                          | `assetMetadata.dam:numPages`                                |
| Word pages                         | `assetMetadata.dam:pages`                                   |
| property exists / is non-empty     | `{"exists": {"field": "assetMetadata.<field>"}}`            |
| property is empty / does not exist | `{"not": [{"exists": {"field": "assetMetadata.<field>"}}]}` |


For tenant-defined audit/status metadata, use the custom-field resolver instead of hardcoded field names. When a resolver match safely corresponds to the user's requested label:

- For value/status filters, use an exact `term` on the resolved OpenAPI field with the user's explicit value or the safest resolved stored value.
- For non-empty checks, use `exists` on the resolved field and include that field in projection.
- For missing/empty checks, use `not` around `exists` on the resolved field; do not project the field.
- For display-only reports, include the resolved field in `projectedFields.includes` without adding a query clause.
- If the user names a business label but no safe field is resolved, do not invent an `assetMetadata.*` path or controlled value. Keep the label as concise `HYBRID` text, or ask for the exact metadata field when a structured filter is required.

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

Route broad media filters only from explicit media wording such as image, photo, picture, video, audio, PDF, document, shot, or named file formats. Keep this routing in audits and reports when the media word describes the assets being inspected. Do not infer MIME from mood-only phrases, "scene", "representation", "vibe", "visual style", or qualitative words. Treat landscape and portrait as semantic concepts unless the user gives numeric dimensions or asks for orientation metadata. After routing generic media words to the format filter, always drop them from unfielded text and keep the remaining content terms, even when only a single modifier such as "hero" remains as the theme. Standalone media words such as image, images, photo, photos, picture, pictures, shot, shots, video, or videos are routed format intent, not part of a distinguishing phrase: send them to the corresponding `repositoryMetadata.dc:format` `startsWith` filter and remove them from the text. Do not preserve compound phrases like "hero images", "couple shots", "lifestyle shot", or "product shot" in the semantic text; keep only the non-media modifier ("hero", "couple", "lifestyle", "product") plus the format filter, even when that modifier is a single style adjective. Asset-form words such as logo, icon, banner, packaging, and label are not media words: keep them in the text and do not map them to a MIME filter.

Exception: do not route extensions inside filename-like tokens to MIME filters. Tokens like `<filename>.pdf`, `<filename>.mp4`, and `<filename>.png` are filename-like search terms unless the user separately asks for PDF, video, image, or another format category.

For page-count filters, apply both `assetMetadata.dam:numPages` and `assetMetadata.dam:pages` as alternatives unless the current API schema guarantees only one indexed page-count field for the requested format.

### Status And Publish


| Intent                                    | Mapping                                                                                                                                                                     |
| ----------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| approved                                  | `assetMetadata.dam:assetStatus=approved`                                                                                                                                    |
| rejected                                  | `assetMetadata.dam:assetStatus=rejected`                                                                                                                                    |
| unapproved                                | not approved or missing status                                                                                                                                              |
| no status                                 | missing `assetMetadata.dam:assetStatus`                                                                                                                                     |
| AEM published/replicated                  | `repositoryMetadata.aem:published` date range when available; legacy source fields are `jcr:content/cq:lastReplicated` plus `jcr:content/cq:lastReplicationAction=Activate` |
| Scene7/Dynamic Media Classic published    | `assetMetadata.dam:scene7PublishTimeStamp` date range plus `assetMetadata.dam:scene7FileStatus=PublishComplete`                                                             |
| Dynamic Media sync status/readiness       | `assetMetadata.dam:scene7FileStatus=PublishComplete`; this is separate from Dynamic Media with OpenAPI approval                                                             |
| Dynamic Media with OpenAPI approved       | `assetMetadata.dam:assetStatus=approved` plus `repositoryMetadata.repo:modifyDate` as approval-date proxy; legacy source proxy is `jcr:content/jcr:lastModified`            |
| Dynamic Media published, unspecified type | OR the Scene7/Dynamic Media Classic published group with the Dynamic Media with OpenAPI approved group                                                                      |


If the user says only "published", ask whether they mean AEM publish/replication or Dynamic Media publish unless prior context resolves it. If the user says "Dynamic Media published" without specifying Scene7 or Dynamic Media with OpenAPI, use the combined Dynamic Media OR mapping.

For approval wording, use `assetMetadata.dam:assetStatus`, including phrases such as "approved for delivery". Questions such as "is this approved?", "are these approved?", "approved X?", "approval for X", or requests for only approved assets should add `assetMetadata.dam:assetStatus=approved`; do not treat explicit approval questions as display-only status requests. If the approval wording is tied to a tenant-specific business label, resolve the corresponding custom field before adding a custom metadata filter.

For publication-status displays or published/unpublished breakdowns, query the requested scope and project `repositoryMetadata.aem:published`; do not filter to either side unless the user asks only for published or only unpublished assets. "Published and unpublished" means show both categories, so do not add either an `exists` or `not exists` publication filter. For "published assets" where the user clearly means AEM publish/replication, use `exists` on `repositoryMetadata.aem:published`; for published-date requests use a `range` on `repositoryMetadata.aem:published`, include that field in projection, and sort on it only when the user asks for newest/latest/oldest published assets.

Keep publish mappings grouped. Scene7/Dynamic Media Classic published is one `and` group containing `assetMetadata.dam:scene7FileStatus=PublishComplete` plus any requested `assetMetadata.dam:scene7PublishTimeStamp` range; do not flatten this pair into separate top-level clauses when both are requested. Dynamic Media published, unspecified type, is an `or` of the Scene7 group and the Dynamic Media with OpenAPI approved group. Project `assetMetadata.dam:scene7PublishTimeStamp` for unspecified Dynamic Media published listings so the Scene7-published branch is explainable, but do not add `exists(scene7PublishTimeStamp)` unless the user asks for timestamp presence.

For Dynamic Media sync status, up-to-date status, Scene7 readiness, Scene7 delivery readiness, or explicit publish-state checks, add a query `term` with `assetMetadata.dam:scene7FileStatus=PublishComplete` — this is a required filter in the query, not just a projected field — and also project that field. Sync-status or up-to-date wording alone does not ask for publish time: project `assetMetadata.dam:scene7PublishTimeStamp` only when the user asks for publish time/date, recency, or ordering by publish time. Do not treat unrelated smart-imaging or generic readiness wording as Dynamic Media sync unless the user says Dynamic Media, Scene7, sync, publish state, or delivery readiness.

**Functioning / available / readiness / delivery-readiness wording about Scene7 URLs is a filter, not a display:** add `term(assetMetadata.dam:scene7FileStatus=PublishComplete)` to the query and project that field — do not satisfy it by projecting the field alone. For Dynamic Media with OpenAPI URL checks, do not invent or depend on custom URL-status metadata and do not assume approval metadata proves delivery. Let the thumbnail resolver call each displayed asset's delivery `/metadata` endpoint; each path-matched object in its `assets` array contains `deliveryUrl` and `originalDeliveryUrl` only after a successful, identity-matched metadata response. Scene7 URLs are output as `scene7DeliveryUrl` only when `assetMetadata.dam:scene7FileStatus=PublishComplete`; use that Scene7 status when the user asks for Scene7 URL availability, functioning/available Scene7 URLs, sync status, publish state, or Scene7 delivery readiness. Broken/missing/functioning URL health cannot be proven as a native OpenAPI query clause unless a tenant-specific field is discovered safely at runtime.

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
| width     | `repositoryMetadata.tiff:imageWidth`  |
| height    | `repositoryMetadata.tiff:imageLength` |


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

Every date value in a `range` must include fractional seconds, e.g. `2025-01-01T00:00:00.000Z`. The API returns HTTP 500 for date values without them.

Use ISO 8601 date-time values. Support relative dates, explicit years, open-ended ranges, and metadata date fields. Keep publish dates separate from created, modified, and expiration dates.

Prefer inclusive user-facing boundaries, but encode date-only bounded ranges as half-open intervals. For whole-day, month, quarter, or year requests, including `between X and Y`, `until Y`, and `through Y`, use `gte` for the start and `lt` the day or period after the inclusive end. Use `lte` only when the user gives a precise timestamp upper bound or for numeric size/dimension ranges. Use `gt`/`lt` for clearly exclusive wording such as `strictly after`, `strictly before`, `excluding X`, or `before the start of X`.

For whole-day/month/year ranges, use half-open intervals: `gte` the period start and `lt` the next period start. For example, yesterday is `gte yesterday 00:00:00.000Z` plus `lt today 00:00:00.000Z`; last year is `gte Jan 1` plus `lt next Jan 1`. For explicit `between date A and date B` requests, include date B's whole day by using `gte date A 00:00:00.000Z` plus `lt day-after-date-B 00:00:00.000Z`. Expired assets use `assetMetadata.prism:expirationDate < tomorrow 00:00:00.000Z` so assets expiring today count as expired during the current day.

For date-like metadata properties, map the field through the metadata path rules and use a `range` clause. Business phrasing such as an unexpired license should map to the relevant resolved end-date property when Phase 2 clearly resolves that field.

When the user says "this year" for asset lists, reports, or audits without naming another date field, map it to `repositoryMetadata.repo:createDate >=` January 1 of the current calendar year. Add an upper bound only when the user asks for a whole bounded calendar-year interval or gives an end date. If the user names publish, modified, expiration, or another date property, use the known OpenAPI field or resolved custom date field for that property.

### Dimensions And File Size

Use strict `gt`/`lt` for natural-language comparisons such as `larger than`, `smaller than`, `taller than`, `wider than`, and `shorter than`. Use inclusive `gte`/`lte` for numeric `at least`, `at most`, `between X and Y`, `up to`, and `no more than`. Example: "larger than 2800px" -> `gt: 2800`; "smaller than 3000px" -> `lt: 3000`; "between 2800px and 3000px" -> `gte: 2800, lte: 3000`. Convert file-size units to bytes. Treat exact file-size requests as a narrow range unless the user gives an exact byte value. Treat portrait/landscape as searchable concepts unless the user gives numeric dimensions or explicitly asks for orientation metadata; do not infer image filters, dimension filters, or width/height projection just because qualitative orientation words appear. Do not add a broad image MIME filter merely because the user names image width or image height as dimension fields.

If a shape or orientation word such as square, landscape, or portrait is already expressed by numeric width/height filters in the same request, drop the word completely: no unfielded match, no tag filter, no extra clause for it.

Qualitative quality adjectives never create width/height filters, dimension projections, or semantic text — drop them entirely (see the DROP rules in Query Interpretation). They become a width/height filter only when the user gives a numeric threshold. Ask for a number only when a dimension cutoff is required to fulfill the request.

### Page Count

Use both `assetMetadata.dam:numPages` and `assetMetadata.dam:pages` as alternatives for page-count filters, even when the prompt names a PDF or Word document, unless the current API schema guarantees only one indexed page-count field for that format. `Fewer than 10 pages` maps to `lte: 9`; avoid adding a lower bound unless the user gives one.

### Metadata Presence

Use `exists` for non-empty/populated fields. Use `not` around `exists` for missing/empty fields. "Have tags" maps to non-empty `assetMetadata.cq:tags` and should project tags for verification. "Untagged", "no tags", "without tags", or "anything untagged" maps to `not` around `exists(assetMetadata.cq:tags)` and should not project raw tags unless the user explicitly asks to display the missing field. "Tagged with X" and "tagged for X" map to tag resolution for X, not generic tag presence.

For "missing X or Y", "missing X or missing Y", or "does not have X or Y", use an `or` of `not exists` clauses for the mapped fields. For "missing X and Y", use separate required `not exists` clauses. Keep the default limit and DEFAULT-9 projection.

For non-empty checks, include the checked field in `projectedFields.includes` in addition to DEFAULT-9, and show the actual property value in the response so the user can verify why each asset matched.

For empty checks, including audits of named custom metadata fields, do not require the field in `projectedFields.includes` unless the user also asks to display it; absence is the matching condition. DEFAULT-9 still applies.

For exact custom metadata value lookups, use the primary resolved field only. For non-empty checks where aliases are discovered, OR all known aliases, append each checked field to DEFAULT-9 in `projectedFields.includes`, and show whichever value matched.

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

### Follow-Ups About Returned Results

When the user asks a follow-up that clearly refers to the already returned result page, answer from the preserved results instead of making another AEM API call.
Phrases such as "above results", "these results", "these assets", "those files", "filter these", "from this list", "group these by format", "which of these are PNGs", or "summarize the current results" target the shown result set.
For these turns, post-process the returned assets in memory: filter, group, count, sort for display, or summarize the current page only.

For follow-ups scoped to shown results, do not rerun the search or fetch the next cursor page merely to improve or complete the answer. Fetch the next cursor page only when the user explicitly asks for more/next results.
Run a new search only when the user clearly changes the repository query/scope, asks to search again, or asks for information unavailable in the shown results and confirms that a new search is acceptable.

## Result Presentation

Before listing results, summarize the executed search briefly: resolved tags, metadata assignments, semantic matches, structured filters, and post-processing. Then show concise markdown results with the fields most relevant to the user's request.
Display every asset returned in the current API page unless the user explicitly requested a smaller count or a documented post-processing rule removed a result. Do not omit returned assets because they appear less relevant, have less complete metadata, duplicate a theme, or would make the answer shorter. Mention when more results are available.

Preserve all the projected fields for display and post-processing: `assetId`, path, name, repository ID, format, title, description, tags, size, dimensions, dates, users, expiration, approval status, page counts, Scene7 status, requested analytics fields, resolved custom metadata fields, and autogenerated metadata used for ranking.

## Zero Results

When the final OpenAPI asset search returns 0 results:

1. If the final body was structural-only, stop and report no matches under the explicit constraints. Do not run parent-folder probes, localized-path probes, path fulltext, thinner projections, changed limits, or alternate final bodies.
2. Otherwise, read `/.ao/skills/discovery/references/retry_strategies.md`.
3. Execute the retry levels in order without asking the user for permission.
4. Announce each retry using that file's templates; announcements are status updates, not confirmation prompts.
5. Stop as soon as a retry returns results.
6. Do not exceed seven total retry requests. Count each changed `POST /adobe/assets/search?allowUnsafeSearch=true` retry body as one retry, across all retry levels.

If the final search returns 401 or 403, report the permission or token-scope issue and stop. Do not retry by dropping fields, changing projections or limits, broadening paths, or relaxing user constraints.

Ask for clarification instead of guessing when the AEM author URL is missing, "published" is ambiguous, the requested DAM path is invalid, a custom-field value is unclear, or analytics availability is unknown.
