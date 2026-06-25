# End-to-End Workflow

Phase sequence and decision points for the troubleshooter orchestrator. SKILL.md contains the canonical phase definitions; this file gives the decision tree at a glance.

```
┌─────────────────────────────────────────────────────────────────┐
│ User: "my AEM pipeline failed"                                  │
└─────────────────────┬───────────────────────────────────────────┘
                      │
              Phase 1 │ Gather coordinates (program / pipeline / execution)
                      │ — discover via api_request(service="cm") if missing
                      │ — disambiguate if multiple matches
                      ▼
              Phase 2 │ Fetch execution from CM API
                      │ — verify _embedded.stepStates[] has a FAILED/ERROR/CANCELLED step
                      │ — extract phaseId, stepId, action, commitId, repositoryId, branch
                      │
                      ├─ no failed step → "execution succeeded" → STOP
                      ├─ action != "build" → referral → Phase 9 (no-op cleanup)
                      ▼
              Phase 3 │ Download step logs via execute_code
                      │ — service="cm" gives redirect URL
                      │ — service="cm_logs" inside execute_code saves to /workspace/.logs/step_logs.txt
                      ▼
              Phase 4 │ agent_task → aem-failure-diagnostician
                      │   (PAT + clone + diagnose)
                      │   returns: evidence, affected files, source correlation,
                      │            confidence, remediation guidance
                      │
                      ├─ no affected files → present evidence → Phase 9
                      ▼
              Phase 5 │ Present remediation to user (plain language)
                      ▼
              Phase 6 │ Offer fix?
                      │   conditions: affected files identified + confidence HIGH|MEDIUM
                      │
                      ├─ no → Phase 9 (cleanup)
                      │
                      ▼ (user says yes)
              Phase 7 │ agent_task → aem-fix-applier Mode 1: Apply
                      │   returns: diff + per-file summary
                      ▼
              Phase 8 │ Present diff, ask for approval
                      │
                      ├─ user declines → Phase 9
                      ├─ user requests changes → re-invoke fixer Mode 1
                      ▼ (user approves)
            Phase 8b  │ agent_task → aem-fix-applier Mode 2: Push
                      │   returns: branch name, commit SHA
                      ▼
              Phase 9 │ agent_task → aem-fix-applier Mode 3: Cleanup
                      │   (ALWAYS when the diagnostician ran — including no-fix paths)
                      ▼
            Phase 10  │ Wrap up
                      │   — if pushed: report branch + next steps
                      │   — else: offer to investigate another execution
```

## Decision points

### "Multiple pipelines match the user's input"

Present all candidates with `<programName> / <pipelineName> (program <programId>, pipeline <pipelineId>)`. Ask the user which one. Do not guess.

### "User says it failed, API says it succeeded"

The API is authoritative. Report success and ask if they meant a different execution. Do not proceed.

### "Failed step's `action` is not `build`"

Apply the referral message from `guidelines/scope-boundaries.md`. Do NOT invoke the diagnostician — no PAT has been created yet, so cleanup is a no-op. Offer to investigate another execution.

### "Diagnostician returns no identifiable affected files"

Present the evidence (specific log excerpts) to the user, but do not offer a fix. The diagnostician HAS already created a PAT and cloned the repo — so cleanup (Phase 9) MUST still run.

### "Fix-applier reports the diff is empty"

This means the diagnosis named files that did not actually contain the indicated error. Re-run the diagnostician with the user's permission, or tell the user the fix could not be applied and skip to Phase 9.

### "Push fails with permission denied"

The PAT may lack push permissions for that repository. Report to the user with the `pat_prefix` so they can investigate, then run Phase 9 to revoke the PAT.

### "Cleanup fails"

The PAT may already be revoked, or the API may be transiently unavailable. Warn the user with the `pat_prefix` and instruct them to revoke manually in the Developer Console. Do not retry forever.

## Always-on invariants

- The orchestrator never reads `/workspace/git_credentials.json`.
- Every flow that invoked the diagnostician ends with Phase 9 (cleanup), no exceptions.
- Flows that did NOT invoke the diagnostician (out-of-scope step, no failed step) skip Phase 9 — there is nothing to clean up.
- The orchestrator never invokes `service="cm_logs"` outside `execute_code` (the response is too large for the transcript).
