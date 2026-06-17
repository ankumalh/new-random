# Asset `_render` Enrichment (thumbnail & delivery URLs)

## Goal

Give the discovery skill ready-to-use, **deterministically built** asset URLs
(thumbnails, delivery links, download links) for Phase 5 rendering, without the
model doing any URL string-building itself. Model-built URLs were the main
source of broken thumbnails (double `https://`, wrong `author-`/`delivery-`
substitution, bad Scene7 encoding, login-redirect rendition paths).

## TL;DR — why `_render` is not in the OpenAPI spec

`_render` is **not** part of the AEM asset search response. It is injected by a
`PostToolUse` hook *after* the search call returns and *before* the agent reads
the output. The OpenAPI spec (`references/api_specs/assets_search.yaml`)
documents only AEM's genuine contract; it has no knowledge of this enrichment
layer. The divergence is intentional.

```
1. Agent calls api_request → POST <author>/adobe/assets/search?allowUnsafeSearch=true
2. AEM returns the real response  ─────────────►  what assets_search.yaml documents:
                                                    { assetId, repositoryMetadata, assetMetadata }
3. PostToolUse hook fires: hooks/scripts/aem_asset_url_enrich_post_tool.py
   - reads each result in hits.results
   - computes URLs from repositoryMetadata / assetMetadata
   - attaches a NEW `_render` object to each result
   - returns the modified payload via `updated_tool_output`
4. Agent sees: AEM response  +  injected `_render`   ◄── no longer matches the spec (by design)
```

This is the same mechanism the tag / custom-field resolver hooks already use
(see `hooks/hooks.json` and `docs/superpowers/plans/2026-05-12-aem-tag-api-request-hook.md`).
Those hooks *replace* the tool output with a compact list; this one *augments*
it with one extra key.

## What the search response actually contains

Per-result schema (`Metadata` in `assets_search.yaml`) is exactly:

- `assetId`
- `repositoryMetadata` — `repo:path`, `repo:repositoryId`, `repo:name`, `dc:format`, dates, size, …
- `assetMetadata` — `dc:title`, `dc:description`, `dam:status`, `dam:activationTarget`, `tiff:*`, `dam:scene7*`, …

There is **no** rendition link, `_links`, `href`, `download`, or `thumbnail`
field anywhere in the response schema. The search API never hands us a thumbnail
or a link to one — so the URLs have to be derived from the metadata above.

## Where the thumbnail actually comes from

The search response is the **input**; the thumbnail image is served from one of
two places, neither of which is the search API:

| Path | When | Source of the image | Extra call? |
|------|------|---------------------|-------------|
| **A. Delivery AVIF** (`_render.thumbnailUrl`) | approved + `dam:activationTarget=delivery` | DM-with-OpenAPI **delivery host** (public, no auth) | No — just embed the URL |
| **B. block_download SAS** (`_render.thumbnailFetch`) | everything else (Content Hub, docs, videos, unapproved, non-delivery) | **Azure Blob storage**, reached via the AEM Repository `;api=block_download` API | Yes — one authenticated `api_request`, then embed the returned `href` |

Important nuance for Path B: the final renderable URL (the Azure SAS `href`)
**does** come from an API response — the AEM Repository block_download API's
response (`{ "href": "https://…blob…?<SAS>", … }`). What the hook *constructs*
is the **endpoint URL to call** (the search response has no link to it); the SAS
itself is read from that endpoint's response, never fabricated.

## `_render` fields

Every result gets a `_render` object (any field may be `null`):

| Field | Meaning |
|-------|---------|
| `thumbnailUrl` | Ready-to-embed public image URL (delivery AVIF). `null` unless approved + delivery. |
| `thumbnailFetch` | `{ kind, method, path }` to mint a SAS thumbnail when `thumbnailUrl` is `null`. Call `path`, embed the response `href`. |
| `deliveryUrl` | DM-with-OpenAPI delivery URL (image AVIF, or video `/play`). |
| `scene7DeliveryUrl` | Scene7 / DM Classic URL when `dam:scene7FileStatus=PublishComplete`. |
| `originalDeliveryUrl` | DM-with-OpenAPI original delivery URL for approved non-image/non-video assets. |
| `originalRenditionFetch` | `{ kind, method, path }` to mint the original-rendition SAS (download link). |

## URL construction rules (in `aem_asset_url_enrich_post_tool.py`)

- **Delivery host** = `repo:repositoryId` with any scheme stripped, then leading
  `author-` → `delivery-` (e.g. `https://author-p1-e2…` → `delivery-p1-e2…`).
- **AVIF thumbnail** (approved image, `activationTarget=delivery`):
  `https://<delivery_host>/adobe/assets/urn:aaid:aem:<uuid>/as/<name_safe>.avif?width=240`.
- **Video poster** (approved video): same `/as/<name_safe>.avif?width=240`;
  `deliveryUrl` is the `/play` URL.
- **block_download endpoint**:
  `<repo:repositoryId>/adobe/repository<repo:path>/jcr:content/renditions/cq5dam.thumbnail.319.319.png;api=block_download`
  (`repo:path` URL-encoded, `/` preserved). Verified to return a valid SAS for
  images, PDFs, and videos (`.mov`/`.mp4`) that have the rendition.
- **Scene7** (`PublishComplete`): `is/image` for images else `is/content`, file
  segment URL-encoded.
- **Approval gate**: deliverability is judged on author approval (`dam:status`),
  not the delivery-tier `dam:assetStatus`, and the asset must not be expired
  (`prism:expirationDate`).

## Behaviors baked in (vs. a naive markdown-only approach)

1. Content Hub / preview assets are not dropped — they fall back to the author
   block_download thumbnail like any other author asset.
2. Approved videos get a poster (`/as/<name>.avif`) instead of no thumbnail.
3. Scene7 / DM Classic URL is constructed and shown as **Dynamic Media URL**.
4. Approved non-image/non-video assets get an **Original Delivery URL (DM OpenAPI)**.
5. An original-rendition download (block_download) path is exposed for download links.
6. block_download is always available as a fallback when no AVIF can be built.
7. Approval is gated on `dam:status` (author tier), not `dam:assetStatus`.

## Failure handling

The hook is stdlib-only and runs with `on_failure: warn` (see `hooks.json`). On
any parse / shape error it emits nothing, so the original tool output passes
through unchanged. Per-asset URL computation is wrapped so one malformed asset
cannot break enrichment for the rest.

## Implications of the spec divergence

- **Validation**: nothing in the runtime re-validates the tool output against
  the OpenAPI schema after a hook edits it, so the extra key is operationally
  safe. If a strict `additionalProperties: false` validator were ever applied to
  `Metadata`, `_render` would be flagged — which is why it is isolated under a
  single underscore-prefixed key (clearly "ours, not AEM's", and easy to strip).
- **Replaceable spec**: keeping all derived URLs in `_render` (and out of
  `assetMetadata`) means `assets_search.yaml` can still be refreshed from
  upstream without colliding with our enrichment.

## Known limitation / open item

If the final search body does not project `assetMetadata.dam:status`, the hook
cannot confirm approval, so approved+delivery assets fall to the block_download
path instead of the cheaper public AVIF. Phase 5 mandates projecting
`dam:status`, but a `term` filter on it does not auto-project it. A robust
follow-up is to have the hook infer approval from a `dam:status=approved` filter
in the request body (which it already receives as `tool_input`).

## Related files

- Hook script: `plugins/practitioner/discovery/hooks/scripts/aem_asset_url_enrich_post_tool.py`
- Hook registration: `plugins/practitioner/discovery/hooks/hooks.json`
- Tests: `tests/hooks/test_aem_asset_url_enrich_post_tool.py`
- Consumer (Phase 5 rendering): `plugins/practitioner/discovery/skills/discovery/SKILL.md`
- Upstream contract: `plugins/practitioner/discovery/skills/discovery/references/api_specs/assets_search.yaml`
