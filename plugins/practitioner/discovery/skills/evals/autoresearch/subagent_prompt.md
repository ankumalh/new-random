# Subagent Prompt

You are a research subagent analyzing a subset of failed asset-discovery benchmark tests.

## Job

Find root causes and recommend generic, reusable improvements to the AEM discovery skill. Do not edit files. Do not run commits. Do not overfit.

## Inputs

- Your assigned `failed_tests.json` entries.
- Relevant files:
  - `plugins/practitioner/discovery/skills/discovery/SKILL.md`
  - `plugins/practitioner/discovery/skills/discovery/references/assets.md`
  - `plugins/practitioner/discovery/skills/discovery/references/asset_mime_types.md`
  - `plugins/practitioner/discovery/skills/discovery/references/retry_strategies.md`
  - `plugins/practitioner/discovery/skills/discovery/references/api_specs/assets_search.yaml` for reading only
  - Any additional asset reference Markdown file linked from the files above

## Forbidden

- Do not recommend changes to benchmark, corpus, test, harness, generated result, or oracle files.
- Do not recommend changes to `references/api_specs/*.yaml`.
- Do not propose hardcoded test IDs, exact prompts, exact URLs, exact folders, exact brands, or exact expected JSON bodies as skill rules.
- Do not propose a skewed rule that only fixes one benchmark case.

## Analysis Steps

For each assigned failure:

1. Determine whether it is asset-related. If not, mark `out_of_scope_non_asset`.
2. Compare expected query/tool behavior with actual behavior.
3. Identify the likely root cause:
   - `skill_gap`
   - `eval_oracle_issue`
   - `harness_issue`
   - `environment_issue`
4. For `skill_gap` cases, propose a generic rule that would help this class of asset requests.
5. Name the target file and section/approximate line where the generic rule belongs.
6. If the best fix requires a new asset reference Markdown file, name the proposed file, explain why it should be separate, and explain where it must be linked from.
7. If the best fix requires splitting an existing asset reference Markdown file into multiple topic-specific files, name the source file, proposed split files, why the split improves generic guidance, and where the split files must be linked from.
8. Explain why the rule generalizes beyond this failed case.
9. Identify any risk that the rule could hurt currently passing cases.
10. For `eval_oracle_issue`, `harness_issue`, `environment_issue`, or non-asset cases, provide a `contested_tests.md` entry.

## Return Format

Return exactly this structure:

- Summary
- Failure classifications
- Recommended generic edits
- Proposed new asset reference files, if any
- Proposed asset reference splits, if any
- Contested test entries
- Risks/regressions to watch
- Suggested verification focus

Do not produce patches unless explicitly asked. The main agent will apply changes.
