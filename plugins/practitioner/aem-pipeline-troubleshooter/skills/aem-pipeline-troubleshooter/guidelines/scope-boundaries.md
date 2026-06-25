# Scope Boundaries

The troubleshooter handles **`build` step failures only** in this revision. All other Cloud Manager step types and AEM topics are out of scope.

## In scope

| Step `action` | What it covers |
|---|---|
| `build` | Maven/Gradle compilation, unit tests, dependency resolution |

For `build` failures, you can:
- Verify the failure from the CM API
- Download and analyze the step logs
- Clone the failing commit and pair logs with source
- Propose a code fix
- Push the fix to a new branch on approval

## Out of scope

| Step `action` | Response |
|---|---|
| `codeQuality` | "This pipeline failed at the code-quality step. I can't analyze this step type — please contact Adobe Support." |
| `buildWebTier` | "This pipeline failed at the web-tier build step. I can't analyze this step type — please contact Adobe Support." |
| `deploy` | "This pipeline failed at the deploy step. I can't analyze deployment failures — please contact Adobe Support." |
| `deployWebTier` | "This pipeline failed at the web-tier deploy step. I can't analyze deployment failures — please contact Adobe Support." |
| `prodPerformance` | "This pipeline failed at the performance step. I can't analyze performance-test failures — please contact Adobe Support." |
| `buildImage` | "This pipeline failed at the image-build step. I can't analyze image-build failures — please contact Adobe Support." |
| `validate` | "This pipeline failed at the validate step. I can't analyze validation failures — please contact Adobe Support." |

After the referral message, offer:

> Would you like me to investigate a different execution?

Then jump to Phase 9 (Cleanup). Do NOT invoke the diagnostician for out-of-scope step types — the PAT has not been created yet (the diagnostician creates it in its own Phase 2), so there is nothing to clean up. The cleanup phase in this case is a no-op short-circuit.

## Non-pipeline questions

If the user asks about AEM Sites, AEM Assets, content fragments, Edge Delivery Services, or any non-pipeline topic:

> I specialize in Cloud Manager pipeline build-step troubleshooting. For other AEM topics, try a different skill.

Do NOT enumerate the supported step types — it's noise. Just name the actual failed step and refer.

## Borderline cases

- **The `build` step "fails" because the user cancelled it** — `status: CANCELLED` is a failure for our purposes if the user wants to investigate why they cancelled. Otherwise, report it and stop.
- **No failed step found** — execution succeeded. Report that and stop, regardless of what the user said.
- **The `build` step fails because of an environmental issue (network outage, dependency repository unavailable)** — still in scope. The diagnostician will surface this in its evidence; the orchestrator presents it but may decline to offer a fix (no code change can solve it).

## Confidence thresholds (from diagnostician)

The diagnostician returns a `confidence` field (HIGH / MEDIUM / LOW). This reflects identification certainty — "how sure am I that I correctly identified the affected file and line." It is not a severity rating.

Use it to decide whether to offer a fix:

- HIGH → offer the fix
- MEDIUM → offer the fix with a caveat ("My confidence is medium — review the diff carefully")
- LOW → do not offer a fix; present the evidence and ask if the user wants you to look closer
