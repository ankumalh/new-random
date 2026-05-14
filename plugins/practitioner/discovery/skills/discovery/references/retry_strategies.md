# Retry Strategies for Empty Results

When a search returns 0 results, work through the levels below **in order**. Each level has a gate — skip it if the gate is false. Stop as soon as a level returns results > 0.

**Golden rules:**
- NEVER search `/content/dam` without at least one indexed constraint (fulltext, tagid, or date range). A bare property-only query on the DAM root will timeout.
- NEVER use `fulltext.relPath` in retry queries — most index configurations do not support it and it causes timeouts.
- NEVER add filters that were not in the original query. Retries only *remove* or *relax* existing filters.
- After each retry, tell the user what changed before showing results.

---

## Level 1: Property value discovery & correction

**Gate:** Original query had property predicates (custom fields) AND returned 0 results.

**Why it fails:** Property predicates require exact value match. The user said "german" but the field stores "German" or "de-DE". Or the agent guessed the wrong value entirely.

**Action:**

1. For each property predicate in the failed query, build a **discovery query**:
   - **Remove** the property predicate's value filter (drop `N_property.value`).
   - **Keep** the property path and add an **exists** condition: `N_property=<field_path>` + `N_property.operation=exists`. This ensures only assets that HAVE this field are returned.
   - **Move** the property's value into `fulltext` with the fuzzy prefix `?{}?` to catch near-matches (typos, case differences).
   - **Add** `p.hits=selective` and include the target field in `p.properties=<field_path>` so the actual stored values are visible in results.
   - **Keep** all other filters (tags, path, type, remaining properties) to constrain results.
   - Set `p.limit=5` — we only need a sample to discover the real value.

   Example — original had `1_property=jcr:content/metadata/pfe:summit-language` + `1_property.value=german`:
   ```
   api_request(
       service="aem",
       path="https://author-p123-e456-cmstg.adobeaemcloud.com/bin/querybuilder.json?type=dam:Asset&path=/content/dam&fulltext=?{}?german%20cat&1_property=jcr:content/metadata/pfe:summit-language&1_property.operation=exists&p.hits=selective&p.properties=jcr:content/metadata/pfe:summit-language&p.limit=5",
       method="GET",
   )
   ```

2. **Read the actual values** from the returned hits' `p.properties` output. Look for the closest match to the user's intent (e.g. "German" ≈ "german", "de-DE" ≈ "german").

3. If no hits return (other filters too narrow), widen: drop tag predicates too and retry the discovery query with only `fulltext` + `exists` + `p.properties`.

4. **Rewrite the original query** with the corrected exact value and re-execute. This is the final result query — present results to the user.

5. If correction succeeded for one property but query still returns 0, repeat for the next property predicate. Correct one at a time.

**Announce:**
> No exact match for "[user_value]" in field "[field_name]". Discovered actual value "[corrected_value]" — retrying with corrected value.

---

## Level 2: Alternative filter strategy

**Gate:** Level 1 exhausted (or did not apply) AND the query still returns 0.

**Why it fails:** The agent mapped a user term to the wrong filter type. A resolved tag may actually belong as a value in a tag-type custom field. A property value may work better as a tag. Or the agent picked the wrong custom field from multiple matches.

**Action:**

1. Review every filter predicate in the failed query. For each, consider:
   - A tag predicate term → could it be a value for a tag-type custom field instead? Check if the custom-field hook output returned a tag-type field whose label matches the tag's theme.
   - A tag predicate term → could it be a property value instead? Check known metadata fields: `dam:status` (approved/rejected/expired/pending), `dc:format` (MIME types), built-in date fields.
   - A property predicate term → could it be a tag? Was there a matching tag from Phase 2 that was not used?
   - A custom field predicate → could a different custom field be the right target? Check if the custom-field hook outputs returned multiple matches and the agent picked the wrong one.

2. Rebuild the query with the alternative mapping. Only swap ONE filter at a time — do not change multiple things.

3. If the swap returns results, use it. If not, try the next candidate swap.

4. Maximum 2 alternative-strategy retries. If both return 0, proceed to Level 3.

**Announce:**
> Trying alternative: using "[term]" as [new filter type] instead of [old filter type].

---

## Level 3: Tag subset relaxation

**Gate:** Original query had 1+ tag predicates AND returned 0 results (after Levels 1-2).

**Why it fails:** Tags resolved in Phase 2 may not exist on any matching assets. With multiple tags, AND-combining is strict — no single asset has ALL of them. With a single tag, the resolved tag may simply be wrong or unused.

**Action:**

1. Count the tag predicates (N).
2. **If N ≥ 2, try AND → OR first:** Wrap all tag predicates in a group with `group.p.or=true` so an asset needs ANY tag instead of ALL. This preserves taxonomy signal while relaxing the match. Re-run.
3. **If OR still returns 0 and N ≥ 2:** Remove the least-specific tag. Re-run with N-1 tags (AND-combined). Repeat until 1 tag remains.
4. **If N = 1 (or reduced to 1 and still 0):** Drop the last tag entirely. Move the original tag term back into `fulltext` so it still constrains results semantically. Re-run with no tag predicates.
5. If still 0 after all tags dropped, proceed to Level 4.

**Announce (AND→OR):**
> No assets matched all [N] tags together. Relaxing to match ANY of the tags.

**Announce (tag drop):**
> Removing tag filter "[removed tag]" — retrying with [N-1] tags.

**Announce (single-tag drop):**
> Tag "[tag name]" matched no assets. Dropping tag filter and using "[original term]" as fulltext instead.

---

## Level 4: Semantic fulltext fallback

**Gate:** All previous levels exhausted AND query still returns 0.

**Why it fails:** No combination of structured filters matches any assets. The content may be described differently than expected, or metadata is sparse.

**Action:**

1. Drop ALL tag predicates and ALL property predicates.
2. Collect every search term from the original user query (the terms that were split into tags, custom fields, and fulltext in Phase 2).
3. Build a single fulltext-only query with all terms joined by spaces.
4. Keep structural filters that narrow scope without relying on metadata: `type=dam:Asset`, `path` (if user specified a subfolder), date ranges (if user specified), MIME type filters (if user specified content type like "images" or "videos").
5. Set `p.limit=20`.

   Example — original: "find christmas banners with status approved in /content/dam/campaigns"
   ```
   api_request(
       service="aem",
       path="https://author-p123-e456-cmstg.adobeaemcloud.com/bin/querybuilder.json?type=dam:Asset&path=/content/dam/campaigns&fulltext=christmas%20banners%20approved&p.limit=20",
       method="GET",
   )
   ```

6. If this returns results, **rank them by relevance** before presenting:
   - Scan each hit's title (`dc:title`), description (`dc:description`), tags (`cq:tags`), and path.
   - Score each against the user's original query terms — more matching terms = higher relevance.
   - Present the top 3-5 most relevant results first, with a brief note on why each seems like a match (e.g. "title contains 'christmas'", "tagged with 'banners'").
   - If there are additional results beyond the top 3-5, summarize: "N more results available — would you like to see them?"
   - Caveat: "No structured filters matched, so these are fulltext-ranked. Showing closest matches."

7. If this STILL returns 0: **stop**. Report to the user:
   > No assets found matching "[original query terms]" after trying value correction, tag relaxation, alternative filters, and fulltext search. This may mean the content doesn't exist in the DAM, or uses different terminology. Would you like to try different search terms?

**Announce (if results found):**
> No results with structured filters. Showing closest fulltext matches for "[terms]".

---

## Combining levels (both tags AND properties failed)

If the original query had BOTH tag predicates AND property predicates:

1. Run Level 1 first (property value correction) — tag predicates stay.
2. If still 0, run Level 2 (alternative strategy) — try tag↔property swaps, tag→custom field reassignment.
3. If still 0, run Level 3 (tag relaxation) — AND→OR, then drop tags to fulltext.
4. If still 0, run Level 4 (fulltext fallback).

Do NOT skip ahead. Each level may unlock the next.

---

## Quick reference: what NOT to do in retries

| Anti-pattern | Why it fails | Do instead |
|---|---|---|
| Search `/content/dam` with only property predicates, no fulltext | Full repo scan → timeout | Always include fulltext or tag constraint |
| Use `fulltext.relPath` | Not indexed in most configs → timeout | Use top-level `fulltext` only |
| Add new filters not from original query | Changes user intent | Only remove/relax existing filters |
| Drop path constraint to "search everywhere" | Massive scope → slow/timeout | Keep user's path or `/content/dam` with indexed constraint |
| Retry same query hoping for different result | Deterministic system | Change at least one filter per retry |
| Chain more than 7 retries total | Diminishing returns, wasted tokens | Stop after Level 4 and report to user |
