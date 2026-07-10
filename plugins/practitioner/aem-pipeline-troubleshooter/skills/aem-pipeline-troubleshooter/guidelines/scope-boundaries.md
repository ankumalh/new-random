# Scope Boundaries

The troubleshooter handles **`build`, `buildWebTier`, `codeQuality`, and CONFIG pipeline `deploy` step failures**. Other Cloud Manager step types are out of scope.

## In scope

| Step `action` | Pipeline Type | What it covers |
|---|---|---|
| `build` | any | Maven/Gradle compilation, unit tests, dependency resolution |
| `build` | `WEB_TIER` | Apache/Dispatcher configuration validation, opt-in file checks, forbidden directives, syntax errors, immutable file modifications |
| `codeQuality` | any | SonarQube quality gate breaches, scan failures, rule violations |
| `deploy` | `CONFIG` only | CDN, LogForwarding, MaintenanceTasks, API config errors |

For in-scope failures, you can:
- Verify the failure from the CM API
- Download and analyze the step logs
- For `build`, `buildWebTier`, and CONFIG `deploy`: clone the failing commit and pair logs with source
- For `codeQuality`: analyze SonarQube CSV reports with intelligent prioritization
- Propose a code fix (when applicable)
- Push the fix to a new branch on approval

## Out of scope

| Step `action` | Response |
|---|---|
| `deploy` (non-CONFIG) | "This pipeline failed at the deploy step. I can only analyze CONFIG pipeline deploys — please contact Adobe Support for full-stack deployments." |
| `deployWebTier` | "This pipeline failed at the web-tier deploy step. I can't analyze deployment failures — please contact Adobe Support." |
| `prodPerformance` | "This pipeline failed at the performance step. I can't analyze performance-test failures — please contact Adobe Support." |
| `buildImage` | "This pipeline failed at the image-build step. I can't analyze image-build failures — please contact Adobe Support." |
| `validate` | "This pipeline failed at the validate step. I can't analyze validation failures — please contact Adobe Support." |

After the referral message, offer:

> Would you like me to investigate a different execution?

Then wrap up. Do NOT invoke any specialist for out-of-scope step types — no PAT has been created, so there is nothing to clean up.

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
