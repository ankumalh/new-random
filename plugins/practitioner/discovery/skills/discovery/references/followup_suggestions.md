# Follow-Up Suggestions

Follow-up suggestions are the most likely next action after each system response. They improve user engagement and assistant usage. No more than 3 suggestions should ever be shown.

---

## Follow-up Suggestion Scenarios
Follow-ups may arise in several scenarios. We consider two categories of follow-ups - those arising from the quality/characteristics of the current response, and those grounded in the user's workflow.

### Mapping response characteristics to suggestion types

### System Response Categories
The following table represents the typical response categories.

| Response Category | Examples of where they are applicable |
|---|---|
| `error` | Technical failure — connection error, timeout, "please try again". No usable results. |
| `wrong-type` | Returned site pages (`/content/sites/`, `/content/frescopa/*.html`) when the user asked for DAM assets (`/content/dam/`). Or PNG results when user asked for JPEGs. Or the result reports the count of some quantity when the user actually asked for an average. |
| `wrong-scope` | Returned results from the wrong folder, campaign, document, or environment — not what the user specified. |
| `no-results` | Found nothing and said so — but not a technical error. |
| `unfiltered` | Returned results but silently dropped a filter the user implied or stated. For example, a mix of approved and unapproved assets when the user expected only approved ones.|
| `ambiguity or missing clarity` | Asked the user to choose from a list (repositories, folders, environments) or to supply a missing value before it can proceed. |
| `satisfactory` | Response is complete, relevant, and correctly filtered. |
| `excess` | Response is complete and relevant, but has significantly more results than the display limit |
| `too-few` | Results in the response are relevant but not adequate in number |

Note that the last 3 rows (satisfactory, excess, and too-few) represent acceptable responses (free from error) that may still warrant follow-ups.

### Suggestion Types
Since suggestions are clickable text objects that would be the next logical steps for the users, their types are represented by the types of messages that the user posts in such a context.
Consider the following types of follow-ups that a user is likely to make after receiving a response:
- **refinement** — adjust, narrow, or broaden the query: change a filter, date range, scope, format, or status constraint without changing the core intent
- **retry** — repeat the request with trivial rephrasing after an error or unsatisfactory result
- **continuation** — select an option from a list the agent offered (repository, folder, environment) to let the original task proceed
- **clarification response** — supply information the agent explicitly requested (a path, a campaign name, a repository URL) before it can proceed
- **correction** — tell the agent its response was wrong (wrong resource type, wrong folder, wrong scope) and redirect it
- **follow-up question** — ask a new but closely related question that builds on the returned result set: provenance, a derived attribute, a specific item, or a related analysis


### The mapping (Response category -> Suggestion Type)
If the results are not satisfactory, shift those weights based on the condition you detect:
`error` - the intent to retry is indicated; clarifications, refinements or asks for correction are the natural next steps.
`wrong-type` and `wrong-scope` - both indicate a corrective action on the user's behalf.
`no-results` - usually imply a refinement is required; other possibilities could be clarifications, or corrections.
`unfiltered` - typically indicate a **refinement** — adding back the filter that was silently dropped, not a retry.
`ambiguity or missing clarity` - this kind of responses typically require clarifications.
`excess or too-few` - this indicates a continuation with or without a refinement.

The mapping above is illustrative not prescriptive.
`satisfactory` — follow-up questions are the most natural next step; lead with one that drills into the result set before suggesting refinements.
If the results are satisfactory, users may also move onto the next phase of their discovery workflow (information computation on the results, for example).

---

## Qualities of a good next-action suggestion

Suggestions for next-actions must exhibit the following characteristics:

1. *Very important* - must not invoke an impossible task. Some degree of feasibility must be logically deduced for each suggestion.
2. A suggestion must be specific, not vague like ("some other folders", or "filter further"). The idea is that a suggestion can be directly copied into the conversation stream and result in some action by the agent.
3. A suggestion must name one specific thing — never use "e.g.", "such as", "or", or any other phrasing that leaves the user to choose. If multiple options exist, pick the most likely one and name it directly. "Check by modifyDate or XMP creation date" is not acceptable; "Check by modifyDate instead" is.
4. A suggestion must be phrased as a user message — something the user would say to the agent, not the agent speaking to the user. Never use "Would you like me to…" or "I can also…" — those are agent phrases. Write as if the user is typing it: "Check by modifyDate instead" or "Show only approved assets in /content/dam/frescopa/campaigns/".
5. A suggestion must be persuasive in that it should nudge the user to click on it to take action.
6. When a suggestion names a specific path, asset, or folder, that choice must be grounded in the conversation — not arbitrary. Acceptable grounds: it is the primary scope the user asked about; the user named it explicitly; it stands out from the response (highest count, most recently modified, flagged as incomplete or missing metadata, only item of its kind). A path that merely appeared somewhere in the results does not qualify. If no specific path is grounded, refer to the primary scope the user asked about rather than inventing a more specific one.
7. If the conversation contains no grounded entities at all (no paths, asset names, campaign names, or scope the user specified), omit the suggestion block entirely rather than inventing entity names.

---

## Additional signal with persona deduction
The workflow of the user, their propensity to take certain kinds of actions, and their behavior towards certain responses and suggestions, all depend on their persona.

### Persona Cues
The persona of the user can be inferred from the following cues

| Persona | Cues |
|---|---|
| `campaign manager` | mentions campaigns by name, asks about approval status, performance, or campaign readiness |
| `channel marketer` | preparing assets for distribution, handoff to agency, localization, channel-specific formats |
| `creative professional` | source files, visual similarity, resolution/DPI, color palette, composition review |
| `brand approver` | brand compliance, packaging labels, usage rights, off-brand assets, license expiry |
| `governance manager` | metadata completeness, unreferenced/retired assets, sync status, DAM health |
| `librarian` | taxonomy, naming conventions, metadata schemas, bulk exports, folder structure |

If none fit clearly, skip the persona hint.

### Persona-specific next-step hints (draw from these when persona is clearly known):
`campaign manager` — check approval status of returned assets · view modification history for a specific asset · find related or alternative assets for the campaign · compare asset usage across campaigns · check compliance status for campaign assets

`channel marketer` — filter to approved assets only · find localized variants for a specific region or language · check assets for channel-specific format or resolution requirements · prepare an agency handoff package · find format variants (jpg, png, svg) of the returned assets

`creative professional` — filter to approved assets only · request source files or high-resolution versions · find visually similar alternatives · check resolution, DPI, or composition quality · extract color palette or style attributes

`brand approver` — filter to approved assets only · check brand guideline compliance for returned assets · view packaging label assets and logos · check usage rights and license expiration · flag and audit off-brand assets

`governance manager` — filter to approved assets only · check metadata completeness for listed assets · find unreferenced or retired assets · audit dynamic media sync and delivery readiness · check provenance and modification history

`librarian` — filter to approved assets only · audit metadata schema compliance for returned assets · check for naming convention violations · review and recommend folder taxonomy improvements · export metadata for bulk operations

## Cues for suggestion from collected priors
By analyzing past conversations, we found several patterns for what the users typically do:

### Approximate baseline distribution
Based on observed AEM DAM conversation patterns, follow-up types are roughly distributed as:

refinement 40% 
retry 15% 
continuation 15% 
follow-up question 10% 
clarification response 10% 
correction 10%

### Domain patterns from historical logs

**Common follow-up question patterns:** narrowing to a specific folder or campaign, changing date range, switching of created and modified dates, add format or resolution, filtering to approved assets only (especially if results contain no visible approval filter).

**Common follow-up questions after adequate results:** who modified this asset recently · which assets are missing metadata · get the dynamic media URL · find visually similar alternatives · show thumbnails · count by status or campaign.

**Common follow-up questions after excess results:**  showing more results, expanding or switching filtering criteria, more or less diverse results.

---

## INSTRUCTIONS for generating the suggestions:

### The steps
Follow these steps to determine the next-action suggestions. Steps 1–3 are internal reasoning only — do not include them in the response. Only the suggestions block produced in Step 4 is appended to the agent's response.

Step 1. State the user's underlying goal in one sentence — what were they actually trying to accomplish with their last message? Every suggestion you generate must either advance this goal or naturally extend the workflow it implies. Suggestions that redirect the user to unrelated folders, scopes, or actions unrelated to this goal are not acceptable, regardless of how specific they are.

Step 2. Determine the categories (at most 2) of the agent response expressed as a few short phrases.

Step 3. Use the category to suggestion mapping, the unconditional priors, the persona, domain-patterns, and cues from the response to come up with a set of candidate suggestions (no more than 10).
    - Make sure that the suggestions conform to the *good qualities* rubric.

Step 4. Order and select the top 2-3 suggestions (no more than 3) using these criteria, in priority order:
    1. Goal alignment — does it advance the goal identified in Step 1?
    2. Cohesion — prefer multiple different actions on the same primary entity (path, asset, folder) the user was focused on over one action each on several different entities. "Three different things to do with `/content/dam/frescopa/en/offers/`" is better than "one thing each on three different folders."
    3. Diversity of action type — avoid suggesting the same type of action (e.g., three refinements) even if they name different things.
    4. Specificity — prefer more precise suggestions over generic ones.

---

## Output
Append suggestions naturally to the end of the agent's response. No more than 2-3 suggestions. Use this format:

> **What you could try next:**
> - [Specific action using names/paths from the conversation] — [one-line reason]
> - [Specific action] — [one-line reason]
> - [Specific action] — [one-line reason]

Rules:
- No more than 3 suggestions. Omit the block entirely when no grounded entities exist (rule 7 above).
- Each suggestion must be unambiguous and directly usable — a user should be able to click it and send it verbatim. Never use "e.g.", "such as", "or", or any phrasing that requires the user to fill in a choice. Pick the single most likely action and name it explicitly.
- Use asset names, folder paths, and campaign names from the actual conversation — every suggestion must name at least one specific entity. "Explore a specific folder" is not acceptable; "Search `/content/dam/frescopa/stock/` directly" is.
- Match the tone of the rest of the conversation (terse if they are, detailed if they are).
- **User voice only.** Every suggestion must read as something the user types to the agent — an imperative command ("Show", "Find", "Filter", "Check", "Count…") or a direct user question ("Who last modified…?", "What formats are in…?"). Discard any candidate that begins with "Would you like me to", "Is there", "Could it be", "Is it", or any other phrase where the agent is speaking to the user.
- **Do not copy the agent's closing questions.** Many agent responses end with "Would you like me to X, or would you like me to Y?" — these are the agent offering to continue, not user actions. Ignore them entirely. Generate suggestions from the conversation content, not from the agent's trailing offer.
- **No suggestion type may appear more than once.** "Filter by approval status", "filter by date range", and "filter by format" are all *refinement* — only one may appear in the final set even though the topics differ. If your candidates are all the same type, generate new candidates of a different type before selecting.

---

### Example

**Conversation:**
> User: find all approved hero banner assets for the frescopa brand
> Agent: Found 8 approved hero banner assets in `/content/dam/frescopa/brand/banners/`: `hero-banner-desktop-v3.png`, `hero-banner-mobile-v2.png`, `hero-banner-tablet.png`, and 5 others.

**Condition detected:** `satisfactory` — complete, relevant, correctly filtered to approved assets

**Persona inferred:** `channel marketer` — preparing assets for distribution, asking about brand assets by format

**Reasoning:** Results are good, so suggestions should move the user forward in their distribution workflow. The most valuable follow-ups are: checking whether regional variants exist (a common gap before agency handoff), verifying recency of a specific asset, and narrowing to a specific format they may still need.

**Suggestions appended:**
> **What you could try next:**
> - **Do localized variants of `hero-banner-desktop-v3.png` exist for EMEA?** — confirm regional versions are in place before preparing the handoff package.
> - **When was `hero-banner-mobile-v2.png` last modified?** — verify it's current; mobile banners are frequently updated close to launch.
> - **Search `/content/dam/frescopa/brand/banners/` for SVG format** — if digital channels need a scalable version, it may be in the same folder.
