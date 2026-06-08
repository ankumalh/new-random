# Contested Tests

Use this file for benchmark cases that should not drive generic asset skill edits.

## Entry Format

```md
## <test id>

Category: <eval_oracle_issue | harness_issue | environment_issue | out_of_scope_non_asset>
Prompt summary: <brief paraphrase>
Issue: <specific reason this should not drive a skill edit>
Why not fixed in skill: <why a generic asset-search rule would be wrong or impossible>
Suggested corpus/harness action: <recommended follow-up>
```

## FRS-065

Category: harness_issue
Prompt summary: Find approved campaign assets for rollout readiness in a scoped folder.
Issue: The final body matches the expected query, limit, projection, and sort, but the case failed after a stream timeout/tool-state issue.
Why not fixed in skill: There is no reusable skill change to make when the compared final request is already correct.
Suggested corpus/harness action: Treat body-matching timeout cases as pass or rerun them separately.

## FRS-089

Category: eval_oracle_issue
Prompt summary: Search approved images of couples enjoying coffee after a created-date threshold.
Issue: The only material mismatch is singular versus plural semantic wording.
Why not fixed in skill: Singularizing arbitrary visual subjects as a rule is unnecessary and can be wrong.
Suggested corpus/harness action: Normalize harmless singular/plural variants in semantic text comparison.

## FRS-111

Category: eval_oracle_issue
Prompt summary: Audit channel-specific compliance using a named governance concept.
Issue: The expected query requires an exact governance tag that was not returned by safe tag discovery.
Why not fixed in skill: The skill should not synthesize tenant-specific tag IDs or use tag-field fulltext when a resolver does not expose a safe full-cover tag.
Suggested corpus/harness action: Ensure tag discovery returns the expected full-cover tag, include the exact tag in the prompt, or accept semantic handling when no safe tag is discovered.

## FRS-159

Category: eval_oracle_issue
Prompt summary: Find assets related to a named policy enforcement report.
Issue: The expected query requires an exact report tag that was not returned by safe tag discovery.
Why not fixed in skill: Hardcoding hidden corpus tag IDs or tenant namespaces is not a reusable discovery-skill improvement.
Suggested corpus/harness action: Ensure the resolver exposes the expected tag, make the tag explicit in the prompt, or allow semantic report-title search when no safe tag is discovered.

## FRS-164

Category: environment_issue
Prompt summary: Show approved product images in a scoped product folder.
Issue: The final body matches the expected query, limit, projection, and sort, but the run timed out.
Why not fixed in skill: The failure does not point to incorrect reusable skill behavior.
Suggested corpus/harness action: Rerun the case or treat body-matching timeout cases as pass.

## FRS-168

Category: eval_oracle_issue
Prompt summary: Find approved videos related to Dynamic Media delivery readiness.
Issue: The expected query omits the Dynamic Media readiness gate required by current generic guidance.
Why not fixed in skill: Weakening readiness checks would make Dynamic Media readiness answers less accurate.
Suggested corpus/harness action: Include the readiness gate in expected behavior or change the prompt to ask only for approved videos.

## FRS-173

Category: eval_oracle_issue
Prompt summary: List approved assets in a scoped folder to check Dynamic Media sync status.
Issue: The expected query/projection does not account for the requested sync-status inspection.
Why not fixed in skill: Generic status-report behavior should project fields needed to answer the requested status question.
Suggested corpus/harness action: Include sync-status projection or remove sync-status wording.

## FRS-174

Category: eval_oracle_issue
Prompt summary: Retrieve approved promotional materials for a named campaign and check sync status in a scoped folder.
Issue: The expected body drops both the promotional/campaign content request and the sync-status intent.
Why not fixed in skill: Removing explicit content and status intent would make the skill less faithful to user requests.
Suggested corpus/harness action: Include the semantic/status intent or simplify the prompt to a plain scoped approved-assets listing.

## FRS-181

Category: eval_oracle_issue
Prompt summary: Check a scoped offers folder for smart imaging readiness and compliance.
Issue: The expected query requires approved-only assets although the prompt does not explicitly ask for approved assets.
Why not fixed in skill: Inferring approval from broad readiness/compliance wording would be unsafe for audits that need to inspect all states.
Suggested corpus/harness action: Add approved-only wording or remove the approval-status expectation.

## FRS-182

Category: eval_oracle_issue
Prompt summary: Show assets in a scoped campaigns folder with focus on tagging.
Issue: The expected body omits tag display even though the prompt asks to focus on tagging.
Why not fixed in skill: Generic display/report behavior should include explicitly requested fields.
Suggested corpus/harness action: Include tag projection or remove the tagging focus from the prompt.

## FRS-191

Category: eval_oracle_issue
Prompt summary: Search for warm, cozy, gentle morning-light kitchen assets.
Issue: The expected semantic text injects a domain term not present in the prompt.
Why not fixed in skill: Hidden domain-term injection would overfit the benchmark.
Suggested corpus/harness action: Include the term in the prompt or allow prompt-faithful phrasing.

## FRS-199

Category: eval_oracle_issue
Prompt summary: Show approved images of couples enjoying coffee, sorted by created date.
Issue: The mismatch is singular versus plural semantic wording.
Why not fixed in skill: Singular/plural normalization should be handled by the evaluator, not encoded as a search rule.
Suggested corpus/harness action: Normalize harmless singular/plural variants.

## FRS-227

Category: eval_oracle_issue
Prompt summary: Show approved packaging assets for a new espresso.
Issue: The expected semantic text drops the user-supplied "new" qualifier.
Why not fixed in skill: Dropping product qualifiers by rule would be unsafe for asset search.
Suggested corpus/harness action: Accept the qualifier or remove it from the prompt.

## FRS-229

Category: environment_issue
Prompt summary: List approved assets related to an ABAC policy enforcement report within a date range.
Issue: The expected body requires a hidden exact report tag that was not safely derivable from resolver output in this run.
Why not fixed in skill: Hardcoding hidden corpus tag IDs or tenant namespaces would violate the genericity requirement.
Suggested corpus/harness action: Ensure tag resolution returns the expected tag, include the tag explicitly, or allow a semantic report-title query when no safe tag is discovered.

## FRS-007, FRS-014, FRS-059, FRS-072, FRS-082

Category: eval_oracle_issue
Prompt summary: Visual and creative asset searches with subjective style, setting, mood, or social-scene wording.
Issue: The expected bodies require exact semantic phrasing, synonym choice, morphology, or hidden domain terms rather than accepting prompt-faithful `HYBRID` text.
Why not fixed in skill: A generic asset search rule should condense user wording and avoid hidden terms, but should not force one benchmark-specific phrase for subjective visual intent.
Suggested corpus/harness action: Compare semantic text by normalized terms or accepted equivalents, and put any required domain term directly in the prompt.

## FRS-010

Category: eval_oracle_issue
Prompt summary: Requests using "new" or similar freshness wording without a concrete date range.
Issue: The expected behavior conflicts with generic recency handling by rejecting or requiring calendar-year filtering from ambiguous wording.
Why not fixed in skill: "New" can mean recent presentation rather than a current-year filter; requiring a date range without explicit date wording would be unsafe.
Suggested corpus/harness action: Use explicit "this year" or date-range wording when a calendar range is expected, or allow recency sorting.

## FRS-019

Category: eval_oracle_issue
Prompt summary: Scoped asset listing with a duplicate-check request.
Issue: The expected body rejects projection of duplicate-analysis metadata even though duplicate inspection may require extra evidence fields.
Why not fixed in skill: Forbidding duplicate-related display fields would make generic duplicate review less useful.
Suggested corpus/harness action: Define supported duplicate-check fields explicitly or allow duplicate-evidence projection.

## FRS-047

Category: eval_oracle_issue
Prompt summary: Approved video listing constrained to the current year.
Issue: The expected date range uses only a lower bound instead of the reusable half-open calendar-year interval.
Why not fixed in skill: Half-open ranges avoid leaking into future years and are the safer generic mapping for a named calendar year.
Suggested corpus/harness action: Accept the half-open current-year date range.

## FRS-050

Category: eval_oracle_issue
Prompt summary: Compliance-related count request without a named compliance dimension.
Issue: The expected body maps generic "flagged for compliance" to filename compliance, but the prompt does not say filename, naming, special characters, brand, rights, integrity, visual consistency, or another specific compliance dimension.
Why not fixed in skill: A generic rule that maps all vague compliance wording to filename compliance would mis-handle other compliance checks and audits.
Suggested corpus/harness action: Add the intended compliance dimension to the prompt or accept safe generic compliance handling.

## FRS-051

Category: eval_oracle_issue
Prompt summary: Localized approved launch asset lookup with equivalent semantic wording.
Issue: The mismatch is a harmless generic asset noun in semantic text.
Why not fixed in skill: Encoding one exact generic-noun choice is not reusable asset-search behavior.
Suggested corpus/harness action: Normalize generic asset nouns in semantic text comparison.

## FRS-056

Category: eval_oracle_issue
Prompt summary: Approved vibrant icons for a lively coffee shop atmosphere.
Issue: The actual semantic text preserves the user's plural asset-form word, while the expected text requires the singular equivalent.
Why not fixed in skill: Forcing singularization would conflict with prompt-faithful term preservation and can be wrong for asset-type searches.
Suggested corpus/harness action: Normalize harmless singular/plural variants in semantic text comparison.

## FRS-118

Category: eval_oracle_issue
Prompt summary: Approved images around cozy couple moments with coffee, sorted by created date.
Issue: The expected semantic text injects an unstated action verb and removes explicit user-provided context.
Why not fixed in skill: Adding hidden action words or systematically dropping explicit context would overfit subjective visual prompts.
Suggested corpus/harness action: Accept equivalent concise visual phrases that preserve the user's concrete subject/object without requiring a specific inferred verb.

## FRS-063, FRS-064, FRS-076

Category: eval_oracle_issue
Prompt summary: Dynamic Media URL, sync, or operational-readiness checks.
Issue: The expected bodies disagree with reusable distinctions between URL functioning, sync status, and display/reporting fields.
Why not fixed in skill: Generic guidance should distinguish URL-status filters from Scene7 sync/readiness fields and preserve fields needed to answer status reports.
Suggested corpus/harness action: Split URL-functioning, sync-status, and readiness expectations into separate prompt wording and oracle rules.
