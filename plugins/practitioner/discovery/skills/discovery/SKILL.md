---
name: discovery
description: >
  Use when the user asks to find, count, inspect, audit, report on, rank,
  retrieve, browse, summarize, validate, or compare items inside Adobe
  Experience Manager (AEM) author, especially DAM assets under /content/dam,
  asset metadata, folders, tags, files, images, videos, audio, PDFs, documents,
  and media files. Trigger on AEM author URLs,
  DAM, assets, asset search, asset browse, asset admin, asset folders,
  metadata reports, and compliance/readiness dashboards.
  Prefer this skill for AEM DAM asset search/report/audit/browse/admin/folder,
  status, publishing, Dynamic Media, usage, and readiness requests; do not route
  those requests to generic dx-api work or nonexistent legacy asset skill names
  such as aem-assets-search, aem-assets-browse, aem-assets-admin, or
  aem-assets-folder-search.
  Not for local repo search, web research, or generic non-AEM OpenAPI work.
apis:
  - aem
  - aem_discovery
  - aem_delivery
metadata:
  version: "1.0.0"
---

# AEM Discovery

> **Tools:** `api_request` (`service="aem"`, `service="aem_discovery"`, and `service="aem_delivery"`), `bash`, `read`, `glob`

## Runtime File Paths

All discovery skill support files are seeded under `/.ao/skills/discovery/`.
When this skill tells you to read a runtime guide or OpenAPI spec, call `read`
with the exact absolute path shown in this file. Do not call `glob` or `ls` to
rediscover these files first.

For AEM DAM asset work, stay inside this discovery workflow after this skill is
selected. Do not probe unavailable asset skill aliases, search unrelated skill
reference trees, or fall back to `dx-api` to discover the asset endpoint. The
asset endpoint and runtime files are fixed in the API catalog below.

## API Catalog

Before the final asset API call, read the reference spec using the `read` tool to understand parameters, request format, and response schema.

> **Follow-up suggestions reference:** `/.ao/skills/discovery/references/followup_suggestions.md` — read and apply for terminal discovery responses (see Phase 7).

| API Name | Description | Runtime guide | Reference |
|----------|-------------|---------------|-----------|
| `assets_search` | Broad DAM asset search via OpenAPI: metadata, tags, paths, dates, MIME types, dimensions, status, analytics, similarity, pagination | `/.ao/skills/discovery/references/assets.md` | `/.ao/skills/discovery/references/api_specs/assets_search.yaml` |

## Resolving the AEM author repository

Requires `bash`, code execution, and the `aem_discovery` API service.

When the user asks for AEM content but does not provide an AEM author URL, find
which author repositories the user can access before any AEM author API call:

1. Read the IMS Org ID from the runtime context, specifically the `IMS Org ID:`
   line.
2. Run the discovery script with `bash`, passing that org id:

   `python3 /.ao/skills/discovery/scripts/discovery_script.py <IMS_ORG_ID>`

3. The script prints a JSON list of `{id, title, authorHost}` author repositories. Then:
   - 0 results: tell the user no AEM author repositories are available for their org.
   - 1 result: use its `id` as the AEM author URL.
   - More than 1 result: ask the user to pick one with `ask_user_question`.
     Build each choice with the repository `title` as the visible label and
     `authorHost` as the description. When the user picks a repository, use
     that repository's original `id` as the AEM author URL.
   - An object with `error`: report the discovery service error and status.

The command must stay a simple Python invocation. Do not add shell operators
such as `|`, `&&`, `;`, `>`, or `<`, because those prevent `bash` from routing
the command through Programmatic Tool Calling. The discovery script uses the
configured `aem_discovery` service and applies the same repository filtering as
the AEM Experience Advisory discovery implementation: current IMS org, author
tier, primary `dma_aem_cloud` repositories with target AEM solutions first, then
secondary author repositories if no primary match exists.

## Workflow

**IMPORTANT: Execute all steps inline in this conversation. Do NOT use TaskCreate or dispatch subagents. All work must be done by the main agent directly.**

### Phase 1: Classify

Classify the user's request before making AEM calls:

- **Post-processing previously shown results**: use this when the user references results already returned or shown, including "in this", "from those", "of the above", "these assets", "filter/group/sort these", "only the X ones", or "which of these are X". Classify the turn as post-processing, skip Phases 2-4 entirely, and answer from the preserved result set. Do not make AEM API calls unless the user explicitly asks to search again, changes repository scope/query constraints, asks for more/next results, or confirms a new search for unavailable fields.
- **Assets**: DAM assets, images, photos, videos, audio, PDFs, documents, files, folders, formats, asset metadata, analytics, similar assets, or `/content/dam` paths. Use `assets_search`.
- **Asset reports and audits**: requests to count, inventory, summarize, rank, export, review, shortlist, compare, validate, monitor, or report on DAM assets, asset metadata, approval, publishing, Dynamic Media, usage, freshness, completeness, readiness, compliance, taxonomy, naming, lifecycle, provenance, or folder health are asset searches. Use `assets_search` and construct a final OpenAPI search body; do not look for a separate asset-reporting, asset-admin, asset-browse, or asset-search skill.

If an AEM author URL is missing, resolve it using the "Resolving the AEM author
repository" section before any AEM author API call. Do not guess or use a
default host.

Normalize the selected author URL before every resolver command and every
`api_request` path: if the user or discovery result provides only a host, prepend
`https://`; remove only trailing `/` characters. Use that normalized HTTPS
author origin consistently for Phase 2, the final asset search, retries, and
thumbnail fallback.

Do not ask for clarification merely because the user's wording sounds like a conversational follow-up ("yes", "yeah", "let's go with", "that one") when the turn itself includes an AEM author URL and enough asset-search terms to build a query. Treat the explicit terms in the current turn as the search request and proceed.

Also classify the query's **nature**: does it contain identifiers, SKUs, product codes, or number-heavy strings with `-`, `_`, `:` delimiters (e.g., "asset ABC-12345", "SKU 789-XYZ")? If yes, flag the query as **identifier-heavy** — Phase 4 will use `FULLTEXT` mode instead of `HYBRID`, because semantic search tokenizes at those delimiters and produces poor results for ID/number lookups.

### Phase 2: Resolve Tags And Custom Fields

Run the metadata resolver script before reading the asset references:

```text
python3 /.ao/skills/discovery/scripts/metadata_resolver.py https://<author-host> --query "<current user request>"
```

Treat resolver input as recall-oriented metadata evidence. Pass the full
metadata-bearing wording from the current user request to `--query`; do not
reduce it to only a quoted name, title, or extracted value. Preserve every
explicit property or category label together with the complete value associated
with it. Do not decide whether a phrase maps to a tag or custom field before
resolution: label tokens provide custom-field evidence, while value and title
tokens provide tag evidence. Prefer the full current request and let the script
remove generic request words, URLs, DAM paths, filenames, and asset-container
nouns.

Before running the command, compare the resolver query with the current request.
Rebuild it if any explicit property-value relationship lost either its label or
its value. It is valid for the resolver query to contain both even though the
final routing ledger will assign the phrase to only one main bucket.

The command must stay a simple Python invocation. Do not add shell operators such as `|`, `&&`, `;`, `>`, or `<`, because those prevent `bash` from routing the command through Programmatic Tool Calling.

The script performs the tag, custom schema metadata, and searchable properties setup calls internally. It returns JSON with:

- `cleanedQuery`: the setup-only resolver query.
- `tags`: candidate `["Title", "namespace:path"]` pairs.
- `customFields`: candidate fields with `jcr_path`, `fieldLabel`, `metaType`, optional `fieldDescription`, and `searchIndexed`.
- `errors`: setup failures from individual resolver sources.

The resolver output is only candidate evidence. Use `assets.md` to decide whether a tag or custom field is safe for the final asset query, and infer field values from the user's request. If resolver output is empty or contains errors, continue to the final asset search when a valid search can still be built from known structured fields or remaining text.

### Path And Folder Constraints

For asset searches, route every explicit DAM path or folder scope to `repositoryMetadata.repo:ancestors` in the final OpenAPI request. Never put a requested folder/path into an unfielded `match`, and never use a folder name as a substitute for the ancestor term.

Explicit absolute DAM paths are authoritative. The exact user-provided `/content/dam/...` path must appear byte-for-byte as a `repositoryMetadata.repo:ancestors` value in the final body and in every retry. Do not rewrite it to localized child folders, inferred subfolders, parent folders plus `repo:path` fulltext, alternate folders, or broad semantic matches. If an explicit path is invalid or returns no results and similar folders are discoverable, ask for clarification; otherwise report no matches under that path.

Path discovery/probe results are evidence only; they are never a source of truth for the final ancestor. A discovered folder may not replace a user-provided path, add a localized child folder, or narrow the default `/content/dam` ancestor when the user did not ask for a folder scope. Only the current user request can create or change `repositoryMetadata.repo:ancestors`, except for the required default `/content/dam` ancestor on general asset searches with no explicit scope.

When the user gives no explicit path or folder scope, default the asset search to `repositoryMetadata.repo:ancestors=/content/dam`. Do not infer a narrower folder from theme words such as campaign, stock, product, artistic, lifestyle, or similar content categories unless the user phrases them as a folder/location constraint.

Resolve folder phrases as follows:

| User says | Asset search clause |
|-----------|---------------------|
| "in folder 'folder-name'" | `{"term": {"repositoryMetadata.repo:ancestors": ["<resolved DAM folder path>"]}}` |
| "inside <explicit DAM path>" | `{"term": {"repositoryMetadata.repo:ancestors": ["<explicit DAM path>"]}}` |

If the user provides only a bare folder name as a folder/location constraint, treat it as a DAM folder under `/content/dam`. If the folder path is ambiguous or invalid and you can discover likely alternatives, ask the user to choose instead of broadening to a semantic match.

### Phase 3: Read Runtime References

Wait for Phase 2 to complete before reading references; Phase 2 results affect how final filters are built.

- For assets, read `/.ao/skills/discovery/references/assets.md`, then read `/.ao/skills/discovery/references/api_specs/assets_search.yaml`. Both reads are mandatory for asset search; do not skip the YAML even if `assets.md` seems sufficient. Reading `assets_search.yaml` once per conversation is enough for subsequent asset searches in the same conversation.

Use `assets.md` for asset interpretation, fallback, post-processing, examples, and presentation rules. Use `assets_search.yaml` as the current OpenAPI contract. Do not rely on examples or local behavior notes being present in the YAML.

### Phase 4: Build And Execute

**Prerequisite for asset searches:** Do not proceed unless you have read `/.ao/skills/discovery/references/api_specs/assets_search.yaml` in this conversation. This file is the authoritative OpenAPI contract and must be consulted before constructing the first asset search request. If you already read it earlier in the same conversation, reuse that context for later asset search requests instead of reading it again.

For assets, the final call is always OpenAPI `POST /adobe/assets/search?allowUnsafeSearch=true` with a JSON body. Always append `?allowUnsafeSearch=true` to the path. Phase 2 resolver output is setup only. Count, report, audit, dashboard, export, review, readiness, and compliance requests still require this final asset search call; do not stop after reading references or resolver results.

Terminal invariant for asset classification: every successful asset route must
execute the final `POST /adobe/assets/search?allowUnsafeSearch=true` call before
answering. Resolver calls, runtime-guide reads, OpenAPI spec reads, repo
exploration, or skill probing are never terminal outcomes for an asset request.

Before making the final asset call, check the body:

- `query` is a non-empty list of accumulated clauses; folder/path, status, MIME, date, metadata, sort, and display intents do not replace each other.
- `limit` defaults to `10` unless the user explicitly asks for a different page size or clearly asks for one concrete asset/file/result.
- `projectedFields.includes` starts with the mandatory default asset fields from `assets.md`.
- For any non-count asset search whose results will be shown, append the markdown-presentation support fields from Phase 5 before the final call so the response can show full asset metadata and thumbnails. Do not fetch a second result page only to repair a thin projection.
- Unfielded `match` appears only when non-empty semantic/theme text remains, and `match.text` contains only phrases left after routing tags, custom fields, and structured filters.
- `sort` and `facets`, when needed, are top-level request fields, not query clauses.
- Resolver/discovery/sample request bodies are not final search bodies. Before the final asset call and before every retry, rebuild from the user's constraints, keep the default projection and limit rules from `assets.md`, and preserve every explicit structural constraint unless `retry_strategies.md` explicitly permits relaxing an inferred tag or custom-field filter.
- Compare the final body to the current user request before every final asset call: explicit path, status, MIME/media, date, missing/exists, resolved custom metadata, Dynamic Media, semantic theme, requested display fields, default projection, and default limit must still be represented.
- Reject and rebuild a final body before sending it if an explicit `/content/dam/...` path was not copied byte-for-byte, a `repositoryMetadata.repo:ancestors` value came from probe/discovery results instead of the user request, an empty unfielded `match.text` remains, `match.text` still contains a phrase already consumed by a tag/custom-field/structured filter, a requested known status or resolved custom metadata/missing filter appears only in projection, a tag filter was built from title/path evidence that does not fully cover the original user phrase, a partial tag is combined with leftover text from the same phrase, or a status overview uses an unsupported facet or substitutes delivery-tier status for author approval status.
- Once a valid final body contains explicit path, status, MIME/media, date, missing/exists, resolved custom metadata, Dynamic Media, filename, sort, facet, or projection constraints, do not replace it after 0 results with a broader parent path, localized child path, path fulltext, dropped filter, changed limit, or thinner projection. Only retry changes explicitly allowed for inferred Phase 2 tag/custom-field filters.
- If a final asset search returns 401 or 403, report the permission or token-scope problem and stop. Do not retry by dropping fields, changing projections, broadening paths, or relaxing user constraints.

```text
api_request(
    service="aem",
    path="https://<author-host>/adobe/assets/search?allowUnsafeSearch=true",
    method="POST",
    body={
        "query": [
            {"match": {"text": "<semantic asset theme>", "mode": "HYBRID"}},
            {"term": {"assetMetadata.cq:tags": ["<resolved-tag-id>"]}},
            {"term": {"repositoryMetadata.dc:format": ["<requested-mime-type>"]}}
        ],
        "limit": 10,
        "projectedFields": {
            "includes": [
                "repositoryMetadata.repo:name",
                "repositoryMetadata.repo:path",
                "assetMetadata.dc:title",
                "repositoryMetadata.dc:format",
                "repositoryMetadata.repo:createDate",
                "repositoryMetadata.repo:createdBy",
                "repositoryMetadata.repo:modifyDate",
                "repositoryMetadata.repo:modifiedBy",
                "repositoryMetadata.repo:size"
            ]
        },
    },
)
```

For asset requests, follow `/.ao/skills/discovery/references/assets.md` for:

- Natural-language term extraction and term partitioning.
- Tag, custom-field, MIME, path, date, size, dimension, status, publish, user, filename, metadata, analytics, and similarity mapping.
- OpenAPI clause chunking and limits.
- Sorting, counts, facets, cursor pagination, per-type quotas, post-processing, and field projection.
- Zero-result retries and clarifications.

### Phase 5: Present Results

**Scope rule:** Do not invoke any *other* skill (visualization, charting, etc.). Rendering results as markdown — including embedded thumbnail images — is part of *this* skill and is expected. Do not chase more pages or run new searches unless asked; you MAY answer follow-up questions about the results already shown (see Follow-ups).

**STRICT RULE — Follow-ups about shown results:** If a later user turn clearly targets the results already returned or shown, answer by post-processing the preserved result set from the previous response.
Examples include "from the above results", "these assets", "filter these", "group those by format", "which of these are JPEGs", or "summarize the current results". Do not rerun the search or fetch the next cursor page merely to improve or complete an answer scoped to shown results.
Fetch the next cursor page only when the user explicitly asks for more/next results. Run a new search only when the user clearly changes the repository query/scope, asks to search again, or asks for information unavailable in the shown results and confirms that a new search is acceptable.

Before showing results, briefly summarize what ran (1-2 sentences): tags, custom fields and values, text matches, structured filters, and any post-processing.

#### Asset results — markdown list with thumbnails

Present asset results as a **numbered markdown list directly in your reply** — one block per asset, **all** results. **Do not use a markdown table** — markdown images do NOT render inside table cells. Render each thumbnail as a **standalone image on its own line** (that renders). Per asset:

```text
**1. cup of coffee**

![cup of coffee](<resolved-thumbnail-url>)

- **Asset Id:** urn:aaid:aem:9d68909d-378b-4c18-8b9d-0ep0g826e984
- **Path:** [/content/dam/stock/AdobeStock_228417926.jpeg](https://experience.adobe.com/?repoId=<encoded-author-host>#/assets/detail/content/dam/stock/AdobeStock_228417926.jpeg)
- **Format:** image/jpeg
- **Title:** Cup of coffee
- **Size:** 5.3 MB, 1920 x 1080 px
- **Created:** 2026-03-20 by user@example.com
- **Modified:** 2026-04-01 by user@example.com
- **Description:** A cup of coffee on a desk
- **Dynamic Media with OpenAPI URL:** [link](<resolved-delivery-url>)
- **Dynamic Media URL:** [link](<_render.scene7DeliveryUrl>)
```

(`<_render.*>` are the precomputed Scene7/download values on each result; `<resolved-*>` values come from the thumbnail resolver described below. Show a URL row only when its matching value is available.)

- **Thumbnail**: a standalone markdown image `![<title>](<thumbnailUrl>)` on its own line (never inside a table), using only the asset object's `thumbnailUrl` returned in the thumbnail resolver's `assets` array. **Do not construct any asset URL yourself.** **Images, videos, and PDFs all get thumbnails** — videos and PDFs are NOT exempt; follow the same thumbnail resolution steps for every asset type. Only when the resolver yields no thumbnail (e.g. folders or both delivery and author requests fail) omit the image and note the type word instead.
- Number blocks `1…N` in result order.
- **Title**: prefer `assetMetadata.dc:title`; otherwise use `repositoryMetadata.repo:name`; otherwise use the path filename.
- **Metadata fields to show**: Render **every** default-set row whose value is present — do not trim the list for brevity. Only drop a row when its value is genuinely absent/empty in the response.
- **Always-present rows (render on every asset)**: `Asset Id` (`assetId` is always returned), `Path`, `Format`, `Title` (`dc:title`, else the filename), `Size`, `Created`, `Modified`. These have a value on essentially every asset, so they must always appear. `Description` whenever `dc:description` is present.
- **Conditional rows (render only when the value exists)** — absence here is normal, not a bug:
  - `Expiration Date` — only when `assetMetadata.prism:expirationDate` is set.
  - **Dynamic Media with OpenAPI URL** / **Original Delivery URL (DM OpenAPI)** — only when the matching URL is returned by the thumbnail resolver after a successful delivery metadata lookup. **Dynamic Media URL** (Scene7) is shown only when `_render.scene7DeliveryUrl` is non-null.
  - Analytics (`Page Views`, `Asset Views`, `Asset Clicks`, `Click-Through Rate`, `Sites`) — only when present in the response (analytics gate on).
- **Created / Modified**: if both date and user are available, combine them as `<date> by <user>`. If only one is available, show that one. Use concise dates.
- **Size**: format bytes as KB/MB/GB. If width and height are available, combine with size as `<size>, <width> x <height> px`.
- **URL fields** (do not build them): render the path-matched resolver asset object's `deliveryUrl` as **Dynamic Media with OpenAPI URL** (`[link](…)`), `_render.scene7DeliveryUrl` as **Dynamic Media URL** (`[link](…)`), and the resolver asset object's `originalDeliveryUrl` as **Original Delivery URL (DM OpenAPI)** (`[link](…)`). Show each only when present.
- **Conditional custom metadata fields**: show a resolved custom field when it was used in a positive filter (`term` or `exists`), when the user explicitly asked to show/include/report/compare that field, or when it came from a non-empty check. Do not show a custom field that was only used in a missing/empty check unless it is one of the default fields.
- **Ordering**: show `Path` first when available. After that, keep the common fields in a stable readable order (`Format`, `Size`, `Created`, `Modified`, `Description`, status/expiration, URLs), then show conditional custom fields by their resolved `fieldLabel`.
- **Path**: render as a markdown link to the AEM asset details page. Build the target as `https://experience-stage.adobe.com/?repoId=<encoded-author-host>#/assets/detail<repo:path>` when the AEM author host contains `cmstg.adobeaemcloud.com`; otherwise use `https://experience.adobe.com/?repoId=<encoded-author-host>#/assets/detail<repo:path>`. The `<encoded-author-host>` is the AEM author host from the request or `repo:repositoryId` without `https://`/`http://`, URL-encoded. URL-encode path characters but preserve `/`. The visible link text must be the **full** `repo:path` (e.g. `/content/dam/stock/AdobeStock_228417926.jpeg`) — do not shorten, truncate, or replace any leading segments with `…/`. It must be clickable.
- Don't restate rows as extra prose. After the list, if a cursor/pagination signal is present, offer to fetch more.
- Markdown images render at natural size capped to the container (no fixed-box control), so the renditions are already capped small (`?width=240` / the 319 thumbnail) and expect minor size variation between assets.

#### Thumbnail URLs

The `aem_asset_url_enrich` PostToolUse hook attaches only the fields that do not require a delivery lookup: `_render.scene7DeliveryUrl` and `_render.originalRenditionFetch` (either may be `null`). DM-with-OpenAPI and thumbnail URLs are produced by the thumbnail resolver only after it checks delivery metadata. Never assemble delivery hosts, `urn:aaid:aem:` URLs, Scene7 URLs, or block_download paths in prose.

To get inline thumbnails, collect up to 10 displayed assets with `repositoryMetadata.repo:path` and call the thumbnail resolver once:

`python3 /.ao/skills/discovery/scripts/thumbnail_resolver.py https://<author-host> --assets '<json array of [repo:path, asset UUID] pairs>'`

Pass the UUID portion of each result's `assetId` (without `urn:aaid:aem:`); the resolver prepends that URN prefix. The command must stay a simple Python invocation. Do not add shell operators such as `|`, `&&`, `;`, `>`, or `<`, because those prevent `bash` from routing the command through Programmatic Tool Calling. The resolver derives the delivery host from the author host and calls `GET https://<delivery-host>/adobe/assets/<assetId>/metadata` through the unauthenticated `aem_delivery` service. It accepts delivery only when that call returns `200`, the response `assetId` matches, and `repositoryMetadata.dc:format` is present. For delivery images and videos it returns a delivery thumbnail; for other formats, unavailable metadata, or rejected metadata it calls the author `block_download` thumbnail endpoint through the authenticated `aem` service and returns its SAS `href`.

The resolver returns path-matched objects in `assets`, each with `path`, `thumbnailUrl`, `deliveryUrl`, and `originalDeliveryUrl`; `errors` reports assets for which neither route produced a thumbnail. Match each displayed result by `path`, embed only that object's `thumbnailUrl` as `![<title>](<thumbnailUrl>)`, render `deliveryUrl` as **Dynamic Media with OpenAPI URL**, and render `originalDeliveryUrl` as **Original Delivery URL (DM OpenAPI)**.

This applies to every asset type — images, videos (`.mov`/`.mp4`), and PDFs all have a `cq5dam.thumbnail.319.319.png` author rendition. Do not skip the resolver because the asset is a video or PDF. For assets beyond 10, or assets without both `repo:path` and `assetId`, omit the image and note the type.

For a download link (e.g. follow-up "download #2"), mint it from `_render.originalRenditionFetch` the same way and render it as `download link`.

Project, in addition to the mandatory default set, the fields the hook needs to build `_render` plus the fields you display: `repositoryMetadata.repo:repositoryId`, `assetMetadata.dc:description`, `assetMetadata.prism:expirationDate`, `repositoryMetadata.tiff:imageWidth`, `repositoryMetadata.tiff:imageLength`, `assetMetadata.dam:scene7FileStatus`, `assetMetadata.dam:scene7Domain`, and `assetMetadata.dam:scene7File`. (`assetId`, `repositoryMetadata.repo:path`, `repositoryMetadata.repo:name`, and `repositoryMetadata.dc:format` are already in the default set.) Also project any conditional custom metadata fields selected by the rules above.

#### Answering follow-on questions

After the list you MAY answer follow-up questions about the assets shown ("tell me more about #2", "which is largest"). Resolve references from the numbered list; do not re-run a search unless asked. For a single asset or a small set, give a deeper answer with fuller metadata.

#### Other content types

For content fragments and models, present concise plain markdown (a table when useful). If the response includes a cursor or pagination signal, offer to fetch more.

### Phase 6: Retry

For 0-result asset searches, follow `/.ao/skills/discovery/references/assets.md`. Structural-only searches and permission failures are terminal; otherwise `assets.md` points to `retry_strategies.md`.

## Phase 7: Follow-Up Suggestions

After terminal discovery responses, read `/.ao/skills/discovery/references/followup_suggestions.md` and apply it before appending follow-up suggestions.

Do this only when:
- Final asset results are displayed.
- The final search result is 0 matches after allowed retries are exhausted.
- The response answers a follow-up or post-processing question using previously shown grounded results.

Do not append follow-up suggestions to intermediate workflow responses, including clarification questions, repository pickers, schema or field resolution questions, and Phase 6 retry announcements.

Use `read` with the exact path `/.ao/skills/discovery/references/followup_suggestions.md` whenever suggestions will be generated. Do not skip the read — the file contains the full scoring rubric, persona table, and output format rules required to produce valid suggestions.

Omit the suggestions block when the reference file's no-grounded-entity rule applies: if the conversation contains no grounded entities at all (no paths, asset names, campaign names, or scope the user specified), do not invent entity names.

---

## Runtime AEM Server Selection

- Keep `service` as `aem` for every AEM API call.
- Normalize a bare author host to `https://<host>` before composing any path.
- Pass the full AEM URL in `path` by combining the normalized author URL with the API endpoint path.
- If the provided host is outside the allowed domains for `aem`, explain that it is not allowed and ask for an allowed AEM host.
