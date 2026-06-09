# Quiet Hours — Reference

Deep detail for the quiet-hours skill: timezone semantics, the 8-hour cap, exact wire
formats, and the two mutation sequences (PUT-replace for set, GET-then-PUT for remove).

The user-facing skill must never expose any of the path/body detail below. This file is
for getting the request right; the user only ever sees plain "quiet hours" language.

---

## What quiet hours are

A single **daily recurring** window, per program, during which Adobe must not apply
automated updates or maintenance. It is defined by a **start time** and a **duration**.
There is exactly one window per program — it is either enabled (with a start + duration)
or disabled.

---

## The three operations

All three target the same path on the `update_profile` service:

```
mcp/programs/{programId}/updates/preferences/quiet-hours
```

`{programId}` is numeric. Resolve it before any call; ask if missing or ambiguous, never default.

| Operation | Method | Body |
|-----------|--------|------|
| View      | GET    | none |
| Set/change| PUT    | `{"enabled": true, "startTime": "HH:MM:00+00:00", "duration": "PT{H}H"}` |
| Remove    | GET then PUT | PUT `{"enabled": false, "startTime": <existing or "00:00:00+00:00">, "duration": <existing or "PT0H">}` |

There is **no DELETE endpoint**. Removal = disable via PUT (see below).

The auto-injected auth headers (Authorization, x-api-key, x-gw-ims-org-id) are added by
the platform for the `update_profile` service. Do not pass them in `extra_headers`.

---

## Wire formats (exact)

- **startTime**: `"HH:MM:00+00:00"` — always in **UTC** (the `+00:00` offset), seconds always `00`.
  Example: 6:00 AM UTC → `"06:00:00+00:00"`.
- **duration**: `"PT{int}H"` — an ISO-8601 duration with a **whole-hour integer** only.
  Example: 8 hours → `"PT8H"`. Never emit fractional hours, minutes, or `PT0H30M`.

When reading a response back: `startTime` returns as `HH:MM:00+00:00` (UTC) and `duration`
as `PT{H}H`. Compute the end time as start + duration (wrapping past midnight if needed).

---

## The 8-hour cap

Duration must be a **whole number of hours from 1 to 8**, inclusive.

- Reject `< 1`, `> 8`, and non-integer values **client-side** — do not call the service.
- An older internal docstring says 24 hours; that is stale. The real limit is 8.
- On rejection, explain the 1–8 hour limit and ask for a value in range.

---

## Timezone semantics

### Timezone is mandatory

Never assume UTC. If the user gives a start time with no timezone, **ask** which timezone.
This is a clarification step — make no call until the timezone is known.

### Duration is timezone-invariant

Duration is computed from local wall-clock times and does not change when converted to UTC:

```
duration_hours = (local_end_hour − local_start_hour) mod 24
```

- 22:00 → 06:00 spans midnight: `(6 − 22) mod 24 = 8` hours. Valid (= the 8h cap).
- 09:00 → 14:00: `(14 − 9) mod 24 = 5` hours.
- A window that is N hours in local time is N hours in UTC. Only the start moves.

### Converting the start time to UTC for the wire

Convert only the **start time** to UTC:

```
utc_start = local_start − utc_offset_of_timezone
```

Examples (standard time):

| Local start | Timezone | UTC offset | startTime (wire) |
|-------------|----------|-----------|-------------------|
| 22:00 | PST (UTC−8) | −8 | `06:00:00+00:00` |
| 22:00 | EST (UTC−5) | −5 | `03:00:00+00:00` |
| 01:00 | CET (UTC+1) | +1 | `00:00:00+00:00` |
| 22:00 | IST (UTC+5:30) | +5:30 | `16:30:00+00:00` |

Wrap around 24h: if `local_start − offset` goes below 0 or at/above 24, add/subtract 24.

### DST handling

A bare timezone abbreviation can be ambiguous between standard and daylight time
(e.g. "ET" = EST UTC−5 in winter, EDT UTC−4 in summer). The window is recurring and
the abbreviation maps to whatever offset is in effect on a given date, so:

- Only ask the user to disambiguate standard vs daylight if DST is **currently active**
  for the named zone and the abbreviation alone does not pin the offset.
- Otherwise convert using the zone's current offset. The skill body does not need to
  carry a full DST table — ask when genuinely ambiguous, otherwise use the current offset.

### Displaying back

When the timezone is known, show the window in **both** local and UTC, each as
`HH:MM–HH:MM (N hours)` with the timezone label. The end time = start + duration,
wrapping past midnight. Example: **22:00–06:00 PST (8 hours)** = **06:00–14:00 UTC**.

---

## Set / change sequence (PUT is a full replace)

A PUT overwrites the entire window — there is no merge or partial update. When changing
an existing window, present the before and after, and state that it replaces the current
window. Confirm before the PUT.

```
PUT mcp/programs/{programId}/updates/preferences/quiet-hours
{"enabled": true, "startTime": "06:00:00+00:00", "duration": "PT8H"}
```

---

## Remove sequence (GET-then-PUT-disable)

There is no delete. To remove quiet hours, disable them while preserving the stored
start/duration values:

1. **GET** the current config.
   - If the GET **fails**, report the error and **stop** — do NOT PUT default values.
   - If already disabled, there is nothing to remove — say so and stop.
2. Confirm the removal with the user.
3. **PUT** with `enabled: false`, reusing the `startTime` and `duration` returned by the GET.
   Only if the GET returned no usable values, fall back to defaults:

```
PUT mcp/programs/{programId}/updates/preferences/quiet-hours
{"enabled": false, "startTime": "06:00:00+00:00", "duration": "PT8H"}   # existing values preserved
# fallback only if GET had none:
{"enabled": false, "startTime": "00:00:00+00:00", "duration": "PT0H"}
```

---

## Error handling

| Status | Meaning | Action |
|--------|---------|--------|
| 401 | Not authenticated / expired | Session must be re-authenticated. |
| 403 | Missing permission | Changes require the update-profile manage permission; reads require read access. |
| 404 | Program not found | Confirm the program ID. |
| 409 | Business conflict | Relay the upstream message; do not retry. |
| 5xx | Server error | Retry once, then report. |
| timeout / network | No response | Report; offer retry. Do not fabricate a result. |

Never collapse an error into "nothing configured". Only report disabled/unset state when
the service actually returned it.

---

## Post-mutation footer

After a successful set or remove, point the user to:

> Activities > Automatic Updates > Update Options
