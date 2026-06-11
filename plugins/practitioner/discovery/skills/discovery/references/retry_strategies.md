# Retry Strategies for Empty Asset Results

When an OpenAPI asset search returns 0 results, work through the levels below **in order**. Each level has a gate; skip it if the gate is false. Stop as soon as a level returns results > 0.

**Golden rules:**
- Temporary latency cap: make at most four total retry requests across all levels. Count each changed `POST /adobe/assets/search?allowUnsafeSearch=true` retry body as one retry. If the fourth retry still returns 0 results, stop and report no matching assets instead of trying more variants.
- Final asset retries use `POST /adobe/assets/search?allowUnsafeSearch=true` with a JSON body.
- Before the first retry, inventory the original user constraints and classify whether the final request is structural-only. If it is structural-only, do not retry. If it is not structural-only, freeze every explicit path, media/MIME, status, date, missing/exists, Dynamic Media, semantic theme, projection, sort, facet, and limit constraint before changing any inferred resolver filters.
- NEVER add filters that were not in the original query.
- The only structured filters that may be replaced by a `HYBRID` fallback are inferred tag filters and inferred custom-property filters that came from Phase 2 API discovery. When replacing them, use the original user theme phrase that caused those filters to be inferred, not the tag ID, metadata field name, folder name, path, or raw custom value by itself. Use `HYBRID` (lexical + semantic), not `FULLTEXT`, because the replacement carries the user's semantic theme phrase.
- Non-indexed custom-field values may already have a `FULLTEXT` companion from the initial query. That companion does not relax the matching requirement: keep the exact custom-field `term` until a retry level explicitly removes, corrects, or replaces it.
- Known OpenAPI mappings are structural constraints, not inferred Phase 2 custom fields. Do not relax or replace author approval status, missing-field checks on known or resolved fields, Dynamic Media clauses, Scene7 publish groups, MIME filters, date ranges, sort, facets, default projection, or explicit limits.
- Never remove, rewrite, relax, or replace explicit structural filters from the user's request, including path/ancestor, MIME or broad media type, date, size, page-count, dimensions, status, user, missing/exists checks on known or resolved fields, Dynamic Media, filename, and exact metadata filters. If a query with only structural filters returns 0 results, report that no matching assets were found instead of broadening the search.
- Explicit DAM paths are immutable during retries. Do not replace them with inferred localized folders, alternate folders, parent folders plus path fulltext, or semantic text.
- Path discovery/probe results may never replace or introduce `repositoryMetadata.repo:ancestors` values. If the user gave an explicit path, every retry keeps that exact byte-for-byte value; if the user gave no path or folder scope, every retry remains without an ancestor clause.
- Explicit semantic `HYBRID` themes and explicit media filters are constraints, not inferred tag/custom-field filters. Preserve them during retries, including surviving term order and punctuation; do not switch `HYBRID` to `FULLTEXT` unless the request is identifier-heavy.
- If there are no inferred Phase 2 tag or custom-field filters left to relax, do not drop an explicit `HYBRID` theme, status filter, media filter, path, or default limit just to find a broader result set. Stop with no matches under the requested constraints.
- Once a valid final body has been sent, do not let a retry become the new final answer by broadening explicit constraints. If no retry gate applies without changing explicit structural constraints, stop with no matches under the requested constraints.
- Retry/sample request projections and limits are temporary. A successful final result query must be rebuilt with the normal default projection and limit rules unless the user requested a different limit or fields.
- If the original final search was structural-only, do not retry or broaden it. This includes explicit path plus status, MIME/media, date, missing/exists, untagged, Dynamic Media, filename, exact metadata, sort, projection, or facet constraints.
- If a final search returns results, stop and present them. Do not keep retrying to find a more oracle-like body.
- If a final search returns 401 or 403, report the permission or token-scope issue and stop. Do not retry by dropping fields, changing limits, broadening paths, or relaxing constraints.
- Do not auto-page with cursors during retry or final presentation unless the user explicitly asks for more results.
- Keep every top-level `query`, `and`, and `or` array at 5 items or fewer. Recursively nest/chunk when needed.
- Keep each `term` clause to one field and at most 20 values.
- Avoid unconstrained match-all searches. Keep structural constraints from the original intent in their structured clauses.
- After each retry, tell the user what changed before showing results.

---

## Level 1: Metadata value discovery & correction

**Gate:** Original query had exact metadata `term` filters from custom fields AND returned 0 results.

**Why it fails:** Exact metadata terms require the stored value. The user might provide a friendly label while the field stores a different casing, code, or option value. Or the agent guessed the wrong value entirely.

**Action:**

1. For each failed custom-field `term`, build a discovery query:
   - Remove that exact `term` filter.
   - Add `{"exists": {"field": "<mapped OpenAPI field>"}}` for the same field.
   - Add the guessed value to a `FULLTEXT` match where useful, keeping other text terms that still constrain the search.
   - Keep other filters from the original query, including tags, path/ancestor, MIME, date, and other metadata filters.
   - Add `projectedFields.includes` with the target field so the actual stored values are visible.
   - Set `limit` to 5; only a sample is needed to discover the real value.

Example — original had `{"term": {"assetMetadata.<resolvedCustomField>": ["<user-value>"]}}`:

```text
api_request(
    service="aem",
    path="<AEM author URL>/adobe/assets/search?allowUnsafeSearch=true",
    method="POST",
    body={
        "query": [
            {"match": {"text": "<user-value> <remaining-theme>", "mode": "FULLTEXT"}},
            {"exists": {"field": "assetMetadata.<resolvedCustomField>"}},
            {"term": {"assetMetadata.cq:tags": ["<resolved-tag-id>"]}},
        ],
        "projectedFields": {
            "includes": ["assetMetadata.<resolvedCustomField>", "assetMetadata.dc:title", "repositoryMetadata.repo:path"]
        },
        "limit": 5,
    },
)
```

2. Read the actual values from the returned field in `assetMetadata` or `repositoryMetadata`. Look for the closest stored value that matches the user's intent.

3. If no hits return because other filters are too narrow, remove only the least essential inferred tag or inferred metadata filter and retry the same discovery pattern. Keep every explicit structural filter from the original request, including path/ancestor, MIME, date, status, missing/exists, and exact metadata constraints.

4. Rewrite the original OpenAPI query with the corrected exact `term` value and re-execute. If the original field was non-indexed and had a `FULLTEXT` companion, update that companion to the corrected value too. This is the final result query for this level.

5. If correction succeeded for one field but the query still returns 0, repeat for the next custom-field `term`. Correct one field at a time.

**Announce:**
> No exact match for "[user_value]" in field "[field_name]". Discovered actual value "[corrected_value]" — retrying with corrected value.

---

## Level 2: Alternative filter strategy

**Gate:** Level 1 exhausted (or did not apply) AND the query still returns 0.

**Why it fails:** A term may have been mapped to the wrong OpenAPI clause. A resolved tag may belong in a tag-type custom field, a custom-field value may be a tag, or a status/MIME/date clue may have been routed as generic text.

**Action:**

1. Review every inferred tag/custom-field clause in the failed query. Preserve explicit structural clauses. For each inferred clause, consider:
   - Tag `term` on `assetMetadata.cq:tags` → could the same tag ID be the value of a tag-type custom metadata field?
   - Metadata `term` → could the value be a resolved AEM tag instead?
   - Text term → could it be a known exact filter such as `assetMetadata.dam:status`, `assetMetadata.dam:assetStatus`, `repositoryMetadata.dc:format`, or a date range?
   - Custom metadata `term` → could a different custom field from Phase 2 be the right target?

2. Rebuild the OpenAPI body with ONE alternative mapping at a time. Do not change multiple things in the same retry, and do not change explicit path, status, MIME, date, missing/exists, or exact metadata filters.

3. If the swap returns results, use it. If not, try the next candidate swap.

4. Maximum 2 alternative-strategy retries. If both return 0, proceed to Level 3.

**Announce:**
> Trying alternative: using "[term]" as [new filter type] instead of [old filter type].

---

## Level 3: Tag subset relaxation

**Gate:** Original query had 1+ tag `term` filters on `assetMetadata.cq:tags` AND returned 0 results after Levels 1-2.

**Why it fails:** Tags resolved in Phase 2 may not exist on any matching assets. With multiple tags, strict AND behavior is often too narrow; with a single tag, the resolved tag may simply be wrong or unused.

**Action:**

1. Count the tag clauses (N).
2. If N >= 2, try AND -> OR first: replace the separate tag requirements with one nested `or` so an asset needs ANY tag instead of ALL tags. Keep `or` children at 5 or fewer; nest recursively if needed.

Example for two tags:

```json
{
  "or": [
    {"term": {"assetMetadata.cq:tags": ["<resolved-tag-id-1>"]}},
    {"term": {"assetMetadata.cq:tags": ["<resolved-tag-id-2>"]}}
  ]
}
```

3. If OR still returns 0 and N >= 2, remove the least-specific tag. Re-run with N-1 tags using the original strict behavior. Repeat until 1 tag remains, staying within the overall retry limit.

4. If N = 1, or reduced to 1 and still 0, replace the remaining inferred tag filter with a `HYBRID` match that uses the original user theme phrase that produced the tag. Only the inferred tag filter is replaced; all other query parts stay in their existing structured clauses.

Example single-tag drop:

```text
api_request(
    service="aem",
    path="<AEM author URL>/adobe/assets/search?allowUnsafeSearch=true",
    method="POST",
    body={
        "query": [
            {"match": {"text": "<original user theme>", "mode": "HYBRID"}},
            {"term": {"repositoryMetadata.dc:format": ["<requested-mime-type>"]}},
        ],
        "limit": 20,
    },
)
```

5. If still 0 after all tags are dropped, proceed to Level 4.

**Announce (AND -> OR):**
> No assets matched all [N] tags together. Relaxing to match ANY of the tags.

**Announce (tag drop):**
> Removing tag filter "[removed tag]" — retrying with [N-1] tags.

**Announce (single-tag drop):**
> Tag "[tag name]" matched no assets. Replacing the inferred tag filter with a semantic (hybrid) search for "[original theme]".

---

## Level 4: Semantic (HYBRID) fallback

**Gate:** All previous levels exhausted AND query still returns 0.

**Why it fails:** No structured filter combination matches any assets. The content may be described differently than expected, or metadata is sparse.

**Action:**

1. Replace only inferred tag filters and inferred custom-property filters from Phase 2 API discovery.
2. Build the replacement `HYBRID` match from the original user theme phrase that produced those inferred filters.
3. Preserve all structural filters from the original intent in structured clauses.
4. Only inferred tag filters and inferred custom-property filters are replaced by this hybrid clause; all other query parts stay in their existing structured clauses.
5. Set `limit` to 20 unless the user requested a smaller limit.

Example — inferred filters replaced by the original theme while explicit path/status stay fixed:

```text
api_request(
    service="aem",
    path="<AEM author URL>/adobe/assets/search?allowUnsafeSearch=true",
    method="POST",
    body={
        "query": [
            {"match": {"text": "<original user theme>", "mode": "HYBRID"}},
            {"term": {"repositoryMetadata.repo:ancestors": ["<explicit DAM path>"]}},
            {"term": {"assetMetadata.dam:status": ["approved"]}},
        ],
        "limit": 20,
    },
)
```

6. If this returns results, rank them by relevance before presenting:
   - Scan each hit's `assetMetadata.dc:title`, `assetMetadata.dc:description`, `assetMetadata.cq:tags`, `repositoryMetadata.repo:name`, and `repositoryMetadata.repo:path`.
   - Score each against the user's original theme phrase and preserved structured filters; more matching terms means higher relevance.
   - Present the top 3-5 most relevant results first, with a brief note on why each seems like a match.
   - If there are additional results beyond the top 3-5, summarize: "N more results available — would you like to see them?"
   - Caveat: "No structured filters matched, so these are semantically ranked. Showing closest matches."

7. If this still returns 0, stop and report:
   > No assets found matching "[original theme]" after trying value correction, tag relaxation, alternative filters, and semantic search. This may mean the content doesn't exist in the DAM, or uses different terminology. Would you like to try different search terms?

**Announce (if results found):**
> No results with structured filters. Showing closest semantic matches for "[terms]".

---

## Combining levels (both tags AND metadata failed)

If the original query had BOTH tag terms and custom metadata terms:

1. Run Level 1 first (metadata value correction) — tag terms stay.
2. If still 0, run Level 2 (alternative strategy) — try tag-to-metadata and metadata-to-tag swaps.
3. If still 0, run Level 3 (tag relaxation) — AND -> OR, then replace inferred tag filters with the original theme phrase.
4. If still 0, run Level 4 (HYBRID fallback for inferred tag/custom filters only).

Do NOT skip ahead. Each level may unlock the next.

---

## Quick reference: what NOT to do in retries

| Anti-pattern | Why it fails | Do instead |
|---|---|---|
| Build a final asset retry as a GET URL with asset predicates | The asset search spec is OpenAPI POST JSON | Use `POST /adobe/assets/search` with `body.query` clauses |
| Put more than 5 siblings in `query`, `and`, or `or` | Violates the OpenAPI schema | Nest/chunk recursively |
| Put more than 20 values in one `term` | Violates the OpenAPI schema | Split into multiple `term` clauses and nest/chunk |
| Add new filters not from original query | Changes user intent | Only remove, relax, or remap existing intent |
| Drop every constraint and search everything | Too broad and low quality | Keep useful text plus all explicit structural filters such as path/ancestor, date, MIME, size, page-count, dimensions, status, and exact metadata constraints |
| Retry the same body hoping for different results | Deterministic system | Change at least one clause per retry |
| Chain more than 4 retries total | Diminishing returns, wasted tokens | Stop after the fourth retry and report to the user |
