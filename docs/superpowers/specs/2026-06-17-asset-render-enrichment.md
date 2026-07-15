# Asset rendering and delivery metadata resolution

## Goal

Give the discovery skill verified thumbnail and delivery URLs without asking the
model to construct URLs and without relying on unsupported `HEAD` requests or
response headers from AO's `api_request` tool.

## Runtime flow

The AEM search response contains `assetId`, repository metadata, and asset
metadata. It does not contain rendition URLs.

For up to ten displayed assets, the agent passes `[repo:path, asset UUID]` pairs to
`thumbnail_resolver.py`:

```text
python3 /.ao/skills/discovery/scripts/thumbnail_resolver.py \
  https://<author-host> \
  --assets '[["/content/dam/example.jpg", "<uuid>"]]'
```

For each valid pair the resolver:

1. Converts the `author-` host to its `delivery-` host.
2. Calls `GET https://<delivery-host>/adobe/assets/<assetId>/metadata` through
   `api_request(service="aem_delivery")` without IMS authentication.
3. Accepts delivery only when the response is HTTP 200, its `assetId` matches
   the requested UUID, and `repositoryMetadata.dc:format` is present.
4. Returns the delivery thumbnail and delivery URL for images/videos.
5. For other formats or rejected/unavailable metadata, calls the author
   `cq5dam.thumbnail.319.319.png;api=block_download` endpoint and returns its SAS
   `href` as the thumbnail.

The `/as/<friendly-name>.avif` name is cosmetic. A live probe confirmed that the
sample delivery asset returned the same image for arbitrary names, so
`repo:path` supplies a readable name while `assetId` identifies the resource.

## Resolver output

The resolver emits JSON with one path-keyed object per resolved asset:

| Field | Meaning |
|-------|---------|
| `assets[].path` | DAM path used to match resolver output back to the displayed search result. |
| `assets[].thumbnailUrl` | Final inline thumbnail URL from delivery or author fallback. |
| `assets[].deliveryUrl` | DM-with-OpenAPI image AVIF or video `/play` URL. |
| `assets[].originalDeliveryUrl` | DM-with-OpenAPI original URL for non-image/video assets whose metadata exists. |
| `errors` | Assets for which neither delivery nor author resolution succeeded. |

`success` is false when input validation fails or any displayed asset cannot
produce a thumbnail through either route.

## PostToolUse hook responsibility

`aem_asset_url_enrich_post_tool.py` no longer builds DM-with-OpenAPI or thumbnail
URLs. It adds only fields that can be deterministically derived without checking
delivery:

| `_render` field | Meaning |
|-----------------|---------|
| `scene7DeliveryUrl` | Scene7 / DM Classic URL when `dam:scene7FileStatus=PublishComplete`. |
| `originalRenditionFetch` | Author `block_download` path used for a requested original download link. |

The hook remains stdlib-only and runs with `on_failure: warn`. On parse or shape
errors it leaves the original tool output unchanged, and one malformed asset
does not prevent enrichment of other results.

## URL rules

- Delivery host: the required leading `author-` becomes `delivery-`; only HTTPS
  `*.adobeaemcloud.com` origins are accepted.
- Asset ID: UUID or `urn:aaid:aem:<uuid>`, normalized to the URN form.
- Image delivery: `/adobe/assets/<assetId>/as/<path-stem>.avif`; thumbnail adds
  `?width=240`.
- Video delivery: `/adobe/assets/<assetId>/play`; poster uses the image delivery
  pattern above.
- Other delivered formats: `/adobe/assets/<assetId>/original/as/<filename>`.
- Author fallback: `/adobe/repository<repo:path>/jcr:content/renditions/
  cq5dam.thumbnail.319.319.png;api=block_download`.
- Scene7: `is/image` for images and `is/content` otherwise.

## Failure handling

- Invalid author origins, DAM paths, and asset IDs are rejected before API calls.
- Metadata errors, non-200 responses, malformed bodies, missing MIME types, and
  asset-ID mismatches use the author thumbnail fallback.
- A successful metadata response for a non-image/video keeps its original
  delivery URL but uses the author thumbnail rendition.
- Metadata and author requests are bounded to ten assets and run concurrently.
- Both production request types are `GET`, matching AO's `api_request` schema and
  manifest policies. Delivery metadata uses the unauthenticated `aem_delivery`
  service; author fallback uses the authenticated `aem` service.
- A well-formed resolver run exits zero even when individual assets have
  structured errors, so Programmatic Tool Calling preserves the usable JSON.
  Malformed CLI JSON, non-array `--assets`, and invalid author origins exit
  nonzero.

## Related files

- Resolver: `plugins/practitioner/discovery/skills/discovery/scripts/thumbnail_resolver.py`
- Resolver tests: `plugins/practitioner/discovery/tests/skills/test_thumbnail_resolver.py`
- Live verifier: `plugins/practitioner/discovery/evals/verify_thumbnail_resolver.py`
- Hook: `plugins/practitioner/discovery/hooks/scripts/aem_asset_url_enrich_post_tool.py`
- Hook tests: `tests/hooks/test_aem_asset_url_enrich_post_tool.py`
- Consumer instructions: `plugins/practitioner/discovery/skills/discovery/SKILL.md`
