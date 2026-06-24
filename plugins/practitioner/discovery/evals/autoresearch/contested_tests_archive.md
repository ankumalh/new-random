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

## FRS-038

Category: eval_oracle_issue
Prompt summary: Search approved images of couples enjoying coffee after a created-date threshold.
Issue: The only material mismatch is singular versus plural semantic wording.
Why not fixed in skill: Singularizing arbitrary visual subjects as a rule is unnecessary and can be wrong.
Suggested corpus/harness action: Normalize harmless singular/plural variants in semantic text comparison.

## FRS-057

Category: eval_oracle_issue
Prompt summary: Audit channel-specific compliance using a named governance concept.
Issue: The expected query requires an exact governance tag that was not returned by safe tag discovery.
Why not fixed in skill: The skill should not synthesize tenant-specific tag IDs or use tag-field fulltext when a resolver does not expose a safe full-cover tag.
Suggested corpus/harness action: Ensure tag discovery returns the expected full-cover tag, include the exact tag in the prompt, or accept semantic handling when no safe tag is discovered.

## FRS-006

Category: environment_issue
Prompt summary: Show approved product images in a scoped product folder.
Issue: The final body matches the expected query, limit, projection, and sort, but the run timed out.
Why not fixed in skill: The failure does not point to incorrect reusable skill behavior.
Suggested corpus/harness action: Rerun the case or treat body-matching timeout cases as pass.

## FRS-062

Category: eval_oracle_issue
Prompt summary: Find approved videos related to Dynamic Media delivery readiness.
Issue: The expected query omits the Dynamic Media readiness gate required by current generic guidance.
Why not fixed in skill: Weakening readiness checks would make Dynamic Media readiness answers less accurate.
Suggested corpus/harness action: Include the readiness gate in expected behavior or change the prompt to ask only for approved videos.

## FRS-061

Category: eval_oracle_issue
Prompt summary: List approved assets in a scoped folder to check Dynamic Media sync status.
Issue: The expected query/projection does not account for the requested sync-status inspection.
Why not fixed in skill: Generic status-report behavior should project fields needed to answer the requested status question.
Suggested corpus/harness action: Include sync-status projection or remove sync-status wording.

## FRS-066

Category: eval_oracle_issue
Prompt summary: Check a scoped offers folder for smart imaging readiness and compliance.
Issue: The expected query requires approved-only assets although the prompt does not explicitly ask for approved assets.
Why not fixed in skill: Inferring approval from broad readiness/compliance wording would be unsafe for audits that need to inspect all states.
Suggested corpus/harness action: Add approved-only wording or remove the approval-status expectation.

## FRS-081

Category: environment_issue
Prompt summary: List approved assets related to an ABAC policy enforcement report within a date range.
Issue: The expected body requires a hidden exact report tag that was not safely derivable from resolver output in this run.
Why not fixed in skill: Hardcoding hidden corpus tag IDs or tenant namespaces would violate the genericity requirement.
Suggested corpus/harness action: Ensure tag resolution returns the expected tag, include the tag explicitly, or allow a semantic report-title query when no safe tag is discovered.

## FRS-007, FRS-043

Category: eval_oracle_issue
Prompt summary: Visual and creative asset searches with subjective style, setting, mood, or social-scene wording.
Issue: The expected bodies require exact semantic phrasing, synonym choice, morphology, or hidden domain terms rather than accepting prompt-faithful `HYBRID` text.
Why not fixed in skill: A generic asset search rule should condense user wording and avoid hidden terms, but should not force one benchmark-specific phrase for subjective visual intent.
Suggested corpus/harness action: Compare semantic text by normalized terms or accepted equivalents, and put any required domain term directly in the prompt.

## FRS-009

Category: eval_oracle_issue
Prompt summary: Search for lifestyle shot assets in a scoped folder with freshness wording.
Issue: The expected semantic text drops the asset-form word from a distinctive shot-type phrase even though the actual query preserves the phrase and separately routes image media.
Why not fixed in skill: A generic rule that strips "shot" from all shot-type phrases would reduce fidelity for lifestyle, office, product, and other meaningful shot categories.
Suggested corpus/harness action: Accept the shot-type phrase as semantically equivalent when the media filter is also present, or make the desired semantic phrase explicit.

## FRS-003, FRS-023

Category: eval_oracle_issue
Prompt summary: Approval-status report or breakdown for assets in a scoped folder.
Issue: The expected body requires an author approval-status category facet even though the current request schema only documents file-format and delivery-status facets, and live behavior rejected the author-status facet.
Why not fixed in skill: A generic rule should not force an API-invalid facet, and substituting delivery-tier status changes the meaning of author approval status.
Suggested corpus/harness action: Align expected facets with the current OpenAPI contract, or accept projecting author approval status without a facet when the facet is unsupported.

## FRS-015

Category: eval_oracle_issue
Prompt summary: Scoped asset listing with a duplicate-check request.
Issue: The expected body rejects projection of duplicate-analysis metadata even though duplicate inspection may require extra evidence fields.
Why not fixed in skill: Forbidding duplicate-related display fields would make generic duplicate review less useful.
Suggested corpus/harness action: Define supported duplicate-check fields explicitly or allow duplicate-evidence projection.

## FRS-028

Category: eval_oracle_issue
Prompt summary: Compliance-related count request without a named compliance dimension.
Issue: The expected body maps generic "flagged for compliance" to filename compliance, but the prompt does not say filename, naming, special characters, brand, rights, integrity, visual consistency, or another specific compliance dimension.
Why not fixed in skill: A generic rule that maps all vague compliance wording to filename compliance would mis-handle other compliance checks and audits.
Suggested corpus/harness action: Add the intended compliance dimension to the prompt or accept safe generic compliance handling.

## FRS-030

Category: eval_oracle_issue
Prompt summary: Approved vibrant icons for a lively coffee shop atmosphere.
Issue: The actual semantic text preserves the user's plural asset-form word, while the expected text requires the singular equivalent.
Why not fixed in skill: Forcing singularization would conflict with prompt-faithful term preservation and can be wrong for asset-type searches.
Suggested corpus/harness action: Normalize harmless singular/plural variants in semantic text comparison.

## FRS-059

Category: eval_oracle_issue
Prompt summary: Approved images around cozy couple moments with coffee, sorted by created date.
Issue: The expected semantic text injects an unstated action verb and removes explicit user-provided context.
Why not fixed in skill: Adding hidden action words or systematically dropping explicit context would overfit subjective visual prompts.
Suggested corpus/harness action: Accept equivalent concise visual phrases that preserve the user's concrete subject/object without requiring a specific inferred verb.

## FRS-082

Category: eval_oracle_issue
Prompt summary: Approved PDF assets for a named policy enforcement report within an explicit created-date range.
Issue: The expected body requires an exact tenant-specific report tag, but the recorded tag resolver returned no safe full-cover tag for the report title.
Why not fixed in skill: Hardcoding or inventing hidden tenant tag IDs would violate reusable asset-search behavior; when the resolver returns no safe tag, semantic report-title search is the generic fallback.
Suggested corpus/harness action: Ensure tag resolution exposes the expected tag, include the exact tag in the prompt, or allow semantic title search when no safe tag is discovered.

## FRS-041

Category: eval_oracle_issue
Prompt summary: Dynamic Media URL, sync, or operational-readiness checks.
Issue: The expected bodies disagree with reusable distinctions between URL functioning, sync status, and display/reporting fields.
Why not fixed in skill: Generic guidance should distinguish URL-status filters from Scene7 sync/readiness fields and preserve fields needed to answer status reports.
Suggested corpus/harness action: Split URL-functioning, sync-status, and readiness expectations into separate prompt wording and oracle rules.
