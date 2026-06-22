---
name: discovery
description: >
  Use when the user asks to find, count, inspect, audit, report on, rank,
  retrieve, browse, summarize, validate, or compare items inside Adobe
  Experience Manager (AEM) author, especially DAM assets under /content/dam,
  asset metadata, folders, tags, files, images, videos, audio, PDFs, documents,
  Content Fragments, or Content Fragment Models. Trigger on AEM author URLs,
  DAM, assets, asset search, asset browse, asset admin, asset folders,
  metadata reports, compliance/readiness dashboards, and content fragments.
  Prefer this skill for AEM DAM asset search/report/audit/browse/admin/folder,
  status, publishing, Dynamic Media, usage, and readiness requests; do not route
  those requests to generic dx-api work or nonexistent legacy asset skill names
  such as aem-assets-search, aem-assets-browse, aem-assets-admin, or
  aem-assets-folder-search.
  Not for local repo search, web research, or generic non-AEM OpenAPI work.
apis:
  - aem
  - aem_discovery
metadata:
  version: "1.0.0"
---

# AEM Discovery

> **Tools:** `api_request` (`service="aem"` and `service="aem_discovery"`), `bash`, `read`, `glob`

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

Pick one or more APIs based on the user's intent. Before calling an API, read its reference spec using the `read` tool to understand parameters, request format, and response schema.

| API Name | Description | Runtime guide | Reference |
|----------|-------------|---------------|-----------|
| `assets_search` | Broad DAM asset search via OpenAPI: metadata, tags, paths, dates, MIME types, dimensions, status, analytics, similarity, pagination | `/.ao/skills/discovery/references/assets.md` | `/.ao/skills/discovery/references/api_specs/assets_search.yaml` |
| `fragments_search` | Search content fragments by model, status, full-text, tags, locale, date ranges | n/a | `/.ao/skills/discovery/references/api_specs/fragments_search.yaml` |
| `models_search` | Search content fragment models by name, config folder, status, replication status, tags | n/a | `/.ao/skills/discovery/references/api_specs/models_search.yaml` |
| `fragments_list` | List/paginate all content fragments with cursor-based pagination | n/a | `/.ao/skills/discovery/references/api_specs/fragments_list.yaml` |
| `fragments_get` | Get a single content fragment by UUID | n/a | `/.ao/skills/discovery/references/api_specs/fragments_get.yaml` |
| `models_list` | List/paginate all content fragment models | n/a | `/.ao/skills/discovery/references/api_specs/models_list.yaml` |
| `models_get` | Get a single content fragment model by Base64URL ID | n/a | `/.ao/skills/discovery/references/api_specs/models_get.yaml` |

## Resolving the AEM author repository

Requires `bash`, code execution, and the `aem_discovery` API service.

When the user asks for AEM content but does not provide an AEM author URL, find
which author repositories the user can access before any AEM author API call:

1. Read the IMS Org ID from the runtime context, specifically the `IMS Org ID:`
   line.
2. Run the discovery script with `bash`, passing that org id:

   `python3 /.ao/skills/discovery/scripts/discovery_script.py <IMS_ORG_ID>`

3. The script prints a JSON list of `{id, title}` author repositories. Then:
   - 0 results: tell the user no AEM author repositories are available for their org.
   - 1 result: use its `id` as the AEM author URL.
   - More than 1 result: ask the user to pick one with `ask_user_question`.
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
- **Content Fragments**: content fragment search, listing, or retrieval. Use `fragments_search`, `fragments_list`, or `fragments_get`.
- **Models**: content fragment model search, listing, or retrieval. Use `models_search`, `models_list`, or `models_get`.

If an AEM author URL is missing, resolve it using the "Resolving the AEM author
repository" section before any AEM author API call. Do not guess or use a
default host.

Do not ask for clarification merely because the user's wording sounds like a conversational follow-up ("yes", "yeah", "let's go with", "that one") when the turn itself includes an AEM author URL and enough asset-search terms to build a query. Treat the explicit terms in the current turn as the search request and proceed.

Also classify the query's **nature**: does it contain identifiers, SKUs, product codes, or number-heavy strings with `-`, `_`, `:` delimiters (e.g., "asset ABC-12345", "SKU 789-XYZ")? If yes, flag the query as **identifier-heavy** — Phase 4 will use `FULLTEXT` mode instead of `HYBRID`, because semantic search tokenizes at those delimiters and produces poor results for ID/number lookups.

### Phase 2: Resolve Tags And Custom Fields

Build the resolver query string from the user's request with minimal editing. Keep the user's words in their original order, spelling, hyphenation, punctuation, and singular/plural form; do not rewrite them with synonyms. Drop only:

1. Stop words and conversational filler (a, the, of, for, with, please, can you, anything, got any).
2. Generic request verbs when they only describe the action: find, show, get, list, search, count, report, audit, summarize, export, monitor. Keep them when they are part of a named title (for example "Q3 Compliance Report").
3. The AEM author URL.
4. Explicit path/folder scope: `/content/dam/...` paths and folder names from phrases such as "in folder X", "inside X", "under X", or "from X folder" are path constraints, not discovery terms.

Keep everything else: themes, named campaigns/products/policies, business or metadata dimensions and their state words, media words, status words, and style/mood words. The resolver query string is intentionally broader than the final `HYBRID` text. Do not pre-trim it to the final semantic theme and do not reuse it as the final text; final-text cleanup rules are in `assets.md`.

Before encoding the Phase 2 tag/custom-field lookup queries, derive a cleaned matching query string from the resolver query string by removing generic asset/media/reporting container nouns that do not identify a specific concept, field, or title: `asset`, `assets`, `file`, `files`, `folder`, `folders`, `content`, `item`, `items`, `image`, `images`, `photo`, `photos`, `picture`, `pictures`, `shot`, `shots`, `video`, `videos`, `document`, `documents`, `metadata`, `report`, `audit`, `summary`, `inventory`. Always strip both singular and plural container nouns such as `asset` and `assets`. Keep them only when they are part of a named title or a concrete metadata field/dimension label the user named.

Also preserve a phrase ledger from the cleaned matching query before building the fuzzy `fulltext` form: split into meaningful user concepts, not arbitrary individual words.
Keep visual scenes, product/theme names, campaign/report/policy titles, and business labels as intact phrases unless the user clearly separates independent concepts with commas, "and", "or", or separate clauses.
The fuzzy `fulltext` tag lookup still uses word-level `term~ OR term~` so QueryBuilder can find candidates, but final tag use in `assets.md` must be decided against phrase-level concepts. Do not consume one word from a phrase as a tag and leave the rest as text when the phrase itself is the user's concept.

Send the cleaned matching query string in two different forms:

- **Tag search (`fulltext`)**: split the cleaned matching query string on whitespace, append `~` to every term, and join the terms with ` OR `. A single term becomes `term~`. URL-encode the result. Example: `landscape holiday` → `fulltext=landscape~%20OR%20holiday~`. The fuzzy OR form is required: without a `fulltext` predicate the tag query scans the whole taxonomy and can time out on systems with many tags.
- **Custom-field search (`match_query`)**: URL-encode the cleaned matching query string unchanged.

Never send `match_query` to the tag QueryBuilder call, and never send `fulltext` to the custom-field APIs.

Both encoded forms use the same cleaned matching query string. They must not include stop words, generic request verbs, or generic asset/media/reporting nouns copied from the user query. The only allowed generic additions are the documented state-only append and the setup-only fallback probe.

Examples:

| User says | Cleaned matching query string |
|-----------|--------------|
| "find approved assets" | `approved` |
| "find landscape holiday photos" | `landscape holiday` |
| "show approved product images for summer campaign" | `approved product summer campaign` |
| "event banners with red background" | `event banners red background` |
| "find approved images of Acme outdoor signage" | phrases: `Acme outdoor signage`; matching query: `approved Acme outdoor signage` |
| "find workers installing equipment in a warehouse" | phrases: `workers installing equipment in warehouse`; matching query: `workers installing equipment in warehouse` |

For every asset request, Phase 2 starts with exactly three setup calls: tag search, custom schema metadata, and searchable properties. These three calls are mandatory even for structural-only, generic count/list/report, known OpenAPI-field, and empty-final-text requests. Do not skip them because the final asset search looks buildable from path/status/MIME/date filters. Structural-only only means the final body uses structured clauses and omits unfielded `match` text when no real semantic theme remains.

The cleaned matching query string must not be empty for asset requests because the tag query needs a `fulltext` predicate and the custom-field hooks require `match_query` to return matched fields. If cleanup removes all specific terms, use the shortest safe setup-only probe from the request's remaining explicit state/dimension/display words, such as `status`, `lifecycle`, or the named display field. If nothing explicit survives, default the setup-only probe to `status`. Do not reuse generic asset container nouns from the user query such as `asset`, `assets`, `file`, `files`, `content`, or `items` as the probe unless they are part of an explicit field/title and no more specific term survives. This fallback is only for the three resolver calls; never turn a generic fallback probe into a final unfielded `HYBRID` or `FULLTEXT` clause.

State-only requests: if the request constrains assets by a state word (a value the user wants some metadata dimension to have) but never names the dimension it belongs to, the resolver cannot match a field label from the value alone. Append the generic dimension nouns `status state lifecycle` to the cleaned matching query string. The appended nouns apply only to the three resolver calls; never copy them into the final search body or final `HYBRID` text.

Do not mark an asset request structural-only if a named governance, policy, report, campaign, product, creative title, tenant business dimension, or other business concept remains after routing path/status/MIME/date filters, even when the same words also appear in the folder path. Resolve that remaining concept in Phase 2; if no safe full-cover tag or explicit custom-field mapping exists, keep it as concise `HYBRID` text instead of dropping it.

If the remaining final semantic text is empty after removing routed filters and generic reporting words, still run the three mandatory asset resolver calls with the setup-only cleaned matching query string, but never create an empty `match` clause later. Use only the structured clauses in the final search body.

Resolver calls are setup only. If a final asset search can be built from known structured fields, resolver failures, empty resolver results, or missing tag/custom-field candidates must not prevent the final `POST /adobe/assets/search?allowUnsafeSearch=true` call. Continue with the structured final body instead of ending on resolver output.

For asset requests, call tag search as part of the mandatory three-call setup batch:

```text
api_request(
    service="aem",
    path="<AEM author URL>/bin/querybuilder.json?type=cq:Tag&path=/content/cq:tags&p.hits=selective&p.properties=jcr:path+jcr:title&p.guessTotal=true&p.limit=500&fulltext=<url-encoded fuzzy OR form of the cleaned matching query string>",
    method="GET",
)
```

The discovery plugin's PostToolUse hook fuzzy-ranks the returned tags against the query terms and transforms the response into:

```json
[["Title", "namespace:path"]]
```

This hook output is only a candidate list. A returned tag becomes a final `assetMetadata.cq:tags` filter only when `assets.md` phrase-coverage rules say the tag covers an entire phrase-level concept from the user request.

For asset requests, also call both custom-field metadata APIs in the same mandatory parallel Phase 2 batch. Use the cleaned matching query string, URL-encoded, as `match_query`.

```text
api_request(
    service="aem",
    path="<AEM author URL>/adobe/repository;resource=metadataschemas?doc=custom-schema&match_query=<url-encoded cleaned matching query string>",
    method="GET",
)

api_request(
    service="aem",
    path="<AEM author URL>/adobe/repository;resource=searchableproperties?match_query=<url-encoded cleaned matching query string>",
    method="GET",
)
```

The custom-field PostToolUse hook returns matched fields with `jcr_path`, `fieldLabel`, `metaType`, optional `fieldDescription`, and `searchIndexed` when available. These outputs identify fields only; infer field values from the user's request before final search.

For non-asset non-structural search flows across supported AEM content types, call tag search and any relevant resolver calls before the final content-type API.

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
- For content fragments search, read `/.ao/skills/discovery/references/api_specs/fragments_search.yaml`.
- For content fragments list/get, read `/.ao/skills/discovery/references/api_specs/fragments_list.yaml` or `/.ao/skills/discovery/references/api_specs/fragments_get.yaml`.
- For models search/list/get, read the matching model spec under `/.ao/skills/discovery/references/api_specs/`.

Use `assets.md` for asset interpretation, fallback, post-processing, examples, and presentation rules. Use `assets_search.yaml` as the current OpenAPI contract. Do not rely on examples or local behavior notes being present in the YAML.

### Phase 4: Build And Execute

**Prerequisite for asset searches:** Do not proceed unless you have read `/.ao/skills/discovery/references/api_specs/assets_search.yaml` in this conversation. This file is the authoritative OpenAPI contract and must be consulted before constructing the first asset search request. If you already read it earlier in the same conversation, reuse that context for later asset search requests instead of reading it again.

Construct the final `api_request` using the relevant OpenAPI spec.

For assets, the final call is always OpenAPI `POST /adobe/assets/search?allowUnsafeSearch=true` with a JSON body. Always append `?allowUnsafeSearch=true` to the path. Phase 2 resolver calls are setup only. Count, report, audit, dashboard, export, review, readiness, and compliance requests still require this final asset search call; do not stop after reading references or resolver results.

Terminal invariant for asset classification: every successful asset route must
execute the final `POST /adobe/assets/search?allowUnsafeSearch=true` call before
answering. Resolver calls, runtime-guide reads, OpenAPI spec reads, repo
exploration, or skill probing are never terminal outcomes for an asset request.

Before making the final asset call, check the body:

- `query` is a non-empty list of accumulated clauses; folder/path, status, MIME, date, metadata, sort, and display intents do not replace each other.
- `limit` defaults to `10` unless the user explicitly asks for a different page size or clearly asks for one concrete asset/file/result.
- `projectedFields.includes` starts with the mandatory default asset fields from `assets.md`.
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
    path="<AEM author URL>/adobe/assets/search?allowUnsafeSearch=true",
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

For non-asset requests, use only the selected API spec and the resolved tag data that applies to that content type.

### Phase 5: Present Results

**STRICT RULE — No downstream skill invocation:** After presenting results, do NOT invoke, load, or trigger any other skill (e.g., visualization, visual artifacts, rendering, charting, or any non-discovery skill). The discovery skill is terminal — once results are presented, the task is complete. Do not interpret the results as input for another skill. Do not offer to visualize, render, chart, or graphically display the results unless the user explicitly asks for it in a separate request.

**STRICT RULE — Terminal response after final search:** Once the final selected search request returns results, present a concise answer and stop. Do not continue browsing files, loading other skills, fetching unrelated APIs, executing code, invoking visual artifacts, retrying with alternate bodies, or chasing more pages unless the user explicitly asks for more.

**STRICT RULE — Follow-ups about shown results:** If a later user turn clearly targets the results already returned or shown, answer by post-processing the preserved result set from the previous response.
Examples include "from the above results", "these assets", "filter these", "group those by format", "which of these are JPEGs", or "summarize the current results". Do not rerun the search or fetch the next cursor page merely to improve or complete an answer scoped to shown results.
Fetch the next cursor page only when the user explicitly asks for more/next results. Run a new search only when the user clearly changes the repository query/scope, asks to search again, or asks for information unavailable in the shown results and confirms that a new search is acceptable.

Before showing results, briefly summarize what ran:

- For assets: terms resolved as tags, custom fields and values, HYBRID matches, structured filters, and any post-processing.
- For other content types: the API, key filters, and relevant resolved tags.

Present results as plain markdown. If the response includes a cursor or pagination signal, offer to fetch more.

### Phase 6: Retry

For asset searches with 0 final results, first check whether the final body was structural-only: only explicit path/folder, status, media/MIME, date, size, dimensions, filename, missing/exists, Dynamic Media, resolved custom metadata, analytics, projection, sort, or facet constraints. If it was structural-only, do not retry, sample parent folders, validate by alternate final searches, or broaden; report that no matching assets were found under the explicit constraints. The same terminal rule applies to 401 or 403 responses: report the permission or token-scope issue and do not retry by changing the body.

Before any retry, make a constraint inventory from the current user request:

| Constraint type | Retry rule |
|-----------------|------------|
| explicit DAM path/folder, media/MIME, status/approval, date, size, dimensions, filename, missing/exists, resolved custom metadata, Dynamic Media, analytics, sort, facet, default limit, or requested display field | freeze it exactly except where retry guidance specifically permits custom-field value correction or inferred custom-field relaxation |
| explicit semantic `HYBRID` theme from the user | preserve it unless retry guidance is specifically replacing an inferred resolver filter with the original theme phrase |
| inferred Phase 2 tag/custom-field filters | relax or replace only as allowed by `retry_strategies.md` |
| resolver/sample request projection or limit | treat as diagnostic only; rebuild the final result query from the default projection and default limit rules |

If no retry gate applies without changing explicit constraints, stop with no matches under the requested constraints. Otherwise read `/.ao/skills/discovery/references/retry_strategies.md` and execute the retry cascade exactly as written, in order, with a temporary maximum of four total retry requests.
Asset-search retries are read-only continuations of the user's search request; do not ask the user for permission before running a retry level. Announce what changed, run the retry, and stop as soon as a retry returns results.

For other content types, use the selected API spec and ask a clarification question when filters are ambiguous or no useful retry is defined.

## Runtime AEM Server Selection

- Keep `service` as `aem` for every AEM API call.
- Pass the full AEM URL in `path` by combining the author URL with the API endpoint path.
- If the provided host is outside the allowed domains for `aem`, explain that it is not allowed and ask for an allowed AEM host.
