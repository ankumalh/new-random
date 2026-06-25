# Update-Free Periods — Detailed Rules

This reference holds the precise rules for update-free periods and Adobe planned maintenance
exclusion (code-freeze) periods. The SKILL.md body summarizes these; consult this file before
acting on any schedule, removal, or list request.

## Update-free period vs. code-freeze period

These are two different things and the user controls only one of them.

| | Update-free period | Planned maintenance exclusion period (code freeze) |
|---|---|---|
| Who sets it | The customer (this skill) | Adobe, globally |
| Scope | A single program | Global — applies across the platform, no program ID |
| User can create/edit/remove | Yes | No — view only |
| Purpose | Customer-chosen window with no automatic updates | Adobe-declared window during which updates are held |

When listing a program's update-free periods, ALWAYS also fetch the planned maintenance exclusion
periods and present both as two labeled sections, so the user sees the full picture of when updates
will and will not occur.

## The 7-day rule

An update-free period is **always exactly 7 inclusive days**. The user provides only a start date.

- `endDate = startDate + 6 days` (start day counts, so 7 inclusive days total).
- Example: start `2026-12-20` → covers Dec 20, 21, 22, 23, 24, 25, 26 → end `2026-12-26`.

There is no way to request a longer or shorter period. If the user asks for anything that is not a
single 7-day span (e.g. "two weeks", "Dec 20 through Jan 2", "just three days", "all of December"):

1. Do NOT schedule anything.
2. Explain that an update-free period is always exactly 7 days.
3. Offer concrete 7-day alternatives that fit within or near the requested span, for example the
   first 7 days of the requested range and the last 7 days of it.
4. Ask which 7-day window they want (or whether they want more than one — subject to the limits below).

Treat this as clarification, not an error.

## Upstream limits (enforced server-side)

These constraints are enforced upstream, not by this skill. Do not try to pre-validate or work
around them beyond the 7-day shaping above — let the upstream system be the source of truth:

- **Maximum 3 update-free periods per rolling 365-day window.**
- **Consecutive update-free periods must be at least one week apart.**
- **No overlap** with an existing update-free period or with an Adobe planned maintenance exclusion
  period.

When a schedule request violates any of these, the request fails with a business conflict. Relay the
upstream message to the user **verbatim**. Do NOT retry, and do NOT soften or reinterpret it.

## Conflict semantics

A business conflict can occur on both schedule and removal:

- **On schedule:** the new period breaks one of the limits above (too many in the rolling year,
  too close to another period, or overlapping an existing or planned maintenance exclusion period).
  → Relay the upstream message verbatim. No retry.
- **On removal:** the targeted period has already started or already finished, so it can no longer
  be removed. Only current or future periods are eligible for removal.
  → Explain plainly that the period has already started or ended and cannot be removed. No retry.

## Date formats

- **Accept from the user:** `YYYY-MM-DD`, or natural-language dates you can resolve unambiguously to
  a calendar date. If a date is ambiguous, ask.
- **Send when scheduling:** the start date as an ISO timestamp at midnight UTC —
  `"YYYY-MM-DDT00:00:00Z"`. Only the start date is sent; the end is derived upstream as start + 6 days.
- **`higherEnvsOnly`:** always `false`.
- **Display to the user:** `Month DD, YYYY` (e.g. `December 20, 2026`).

## Request shape (schedule)

POST body to schedule a period:

```json
{ "startDate": "YYYY-MM-DDT00:00:00Z", "higherEnvsOnly": false }
```

Never include `id`, `createdAt`, or `updatedAt` — these are read-only and assigned upstream.

## Response shape (`_embedded`)

List, schedule, and removal responses wrap the period array under an `_embedded` key. Read the
periods from there and surface only these fields:

- `id` — used internally to target a removal; do not show it to the user as an implementation detail,
  but you may use the period's dates to refer to it.
- `startDate`
- `endDate`
- `higherEnvsOnly`

For planned maintenance exclusion (code-freeze) periods, entries marked `deleted == true` are
soft-deleted history. Filter them out unless the user explicitly asks to see history.

## Confirmation gate (this skill's design)

Both scheduling (create) and removal (delete) are mutations and require explicit user confirmation:

1. Present the exact period — program ID, and the start–end dates (or the specific period to remove).
2. Wait for the user to explicitly confirm.
3. Execute.
4. Report the outcome and append the review footer:
   "You can review this under **Activities > Automatic Updates > Update Options**."

Listing update-free periods and viewing planned maintenance exclusion periods are read-only and need
NO confirmation.

## Program context

The program ID is numeric. If it is missing or ambiguous, ask the user. Never guess or apply a
default program.
