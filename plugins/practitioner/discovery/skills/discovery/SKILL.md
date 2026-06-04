---
name: discovery
description: >
  Use when the user asks to search or retrieve items inside Adobe Experience
  Manager (AEM) author, especially DAM assets under /content/dam, asset
  metadata, folders, tags, files, images, videos, audio, PDFs, documents,
  Content Fragments, or Content Fragment Models. Trigger on AEM author URLs,
  DAM, assets, or content fragments; not for local repo search, web research,
  or generic non-AEM OpenAPI work.
apis:
  - aem
metadata:
  version: "1.0.0"
---

# AEM Discovery

> **Tools:** `api_request` (`service="aem"`), `read`, `glob`

## Runtime File Paths

All discovery skill support files are seeded under `/.ao/skills/discovery/`.
When this skill tells you to read a runtime guide or OpenAPI spec, call `read`
with the exact absolute path shown in this file. Do not call `glob` or `ls` to
rediscover these files first.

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

## Workflow

**IMPORTANT: Execute all steps inline in this conversation. Do NOT use TaskCreate or dispatch subagents. All work must be done by the main agent directly.**

### Phase 1: Classify

Classify the user's request before making AEM calls:

- **Assets**: DAM assets, images, photos, videos, audio, PDFs, documents, files, folders, formats, asset metadata, analytics, similar assets, or `/content/dam` paths. Use `assets_search`.
- **Content Fragments**: content fragment search, listing, or retrieval. Use `fragments_search`, `fragments_list`, or `fragments_get`.
- **Models**: content fragment model search, listing, or retrieval. Use `models_search`, `models_list`, or `models_get`.

If an AEM author URL is missing, ask for it before any AEM API call. Do not guess or use a default host.

Also classify the query's **nature**: does it contain identifiers, SKUs, product codes, or number-heavy strings with `-`, `_`, `:` delimiters (e.g., "asset ABC-12345", "SKU 789-XYZ")? If yes, flag the query as **identifier-heavy** — Phase 4 will use `FULLTEXT` mode instead of `HYBRID`, because semantic search tokenizes at those delimiters and produces poor results for ID/number lookups.

### Phase 2: Resolve Tags And Custom Fields

Build a plain query string from the user's request by extracting key themes, filters, categories, and descriptors. Drop generic verbs such as find, show, get, and list. Do not include explicit repository scope terms in `match_query`: `/content/dam/...` paths and folder names from phrases such as "in folder X", "inside X", "under X", or "from X folder" are path constraints, not tag/custom-field discovery terms. URL-encode only this plain text value when using it as `match_query`.

Examples:

| User says | Query string |
|-----------|--------------|
| "find landscape holiday photos" | `landscape holiday photos` |
| "show approved product images for summer campaign" | `approved product images summer campaign` |
| "christmas banners with red background" | `christmas banners red background` |

For every search flow across supported AEM content types, call tag search. Run it in parallel with any other Phase 2 resolution calls:

```text
api_request(
    service="aem",
    path="<AEM author URL>/bin/querybuilder.json?type=cq:Tag&path=/content/cq:tags&p.hits=selective&p.properties=jcr:path+jcr:title&p.guessTotal=true&p.limit=500&match_query=<url-encoded plain query string>",
    method="GET",
)
```

The discovery plugin's `api_request` PreToolUse hook rewrites `match_query` into the QueryBuilder `fulltext` fuzzy OR form. The PostToolUse hook transforms the response into:

```json
[["Title", "namespace:path"]]
```

For assets only, also call both custom-field metadata APIs in the same parallel Phase 2 batch. Use the same encoded `match_query`. Do not add `field_match_*` parameters.

```text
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

The custom-field PostToolUse hook returns matched fields with `jcr_path`, `fieldLabel`, `metaType`, optional `fieldDescription`, and `searchIndexed` when available. These outputs identify fields only; infer field values from the user's request before final search.

### Path And Folder Constraints

For asset searches, route every explicit DAM path or folder scope to `repositoryMetadata.repo:ancestors` in the final OpenAPI request. Never put a requested folder/path into an unfielded `match`, and never use a folder name as a substitute for the ancestor term.

Resolve folder phrases as follows:

| User says | Asset search clause |
|-----------|---------------------|
| "in folder 'campaigns'" | `{"term": {"repositoryMetadata.repo:ancestors": ["/content/dam/campaigns"]}}` |
| "inside /content/dam/brand/summer" | `{"term": {"repositoryMetadata.repo:ancestors": ["/content/dam/brand/summer"]}}` |

If the user provides only a bare folder name, treat it as a DAM folder under `/content/dam`. If the folder path is ambiguous or invalid and you can discover likely alternatives, ask the user to choose instead of broadening to a semantic match.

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

For assets, the final call is always OpenAPI `POST /adobe/assets/search?allowUnsafeSearch=true` with a JSON body. Always append `?allowUnsafeSearch=true` to the path. Phase 2 resolver calls are setup only.

```text
api_request(
    service="aem",
    path="<AEM author URL>/adobe/assets/search?allowUnsafeSearch=true",
    method="POST",
    body={
        "query": [
            {"match": {"text": "product photos", "mode": "HYBRID"}},
            {"term": {"assetMetadata.cq:tags": ["properties:season/holiday"]}},
            {"term": {"repositoryMetadata.dc:format": ["image/jpeg", "image/png"]}}
        ],
        "limit": 20,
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
                "repositoryMetadata.repo:size",
                "assetMetadata.cq:tags"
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

**STRICT RULE — Terminal response after final search:** Once the final selected search request returns results, present a concise answer and stop. Do not continue browsing files, loading other skills, fetching unrelated APIs, or chasing more pages unless the user explicitly asks for more.

Before showing results, briefly summarize what ran:

- For assets: terms resolved as tags, custom fields and values, HYBRID matches, structured filters, and any post-processing.
- For other content types: the API, key filters, and relevant resolved tags.

Present results as plain markdown. If the response includes a cursor or pagination signal, offer to fetch more.

### Phase 6: Retry

For asset searches with 0 final results, stop and read `/.ao/skills/discovery/references/retry_strategies.md`. Follow the retry cascade exactly as written, in order, with a maximum of seven total retries.

For other content types, use the selected API spec and ask a clarification question when filters are ambiguous or no useful retry is defined.

## Runtime AEM Server Selection

- Keep `service` as `aem` for every AEM API call.
- Pass the full AEM URL in `path` by combining the author URL with the API endpoint path.
- If the provided host is outside the allowed domains for `aem`, explain that it is not allowed and ask for an allowed AEM host.
