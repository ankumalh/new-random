# Pipeline Troubleshooter — Workflow

## Full flow

```mermaid
flowchart TD
    U([User]) -->|"fix my pipeline"| ORC

    subgraph ORC["aem-pipeline-troubleshooter (orchestrator)"]
        P1["Phase 1\nGather coordinates\n(list programs, resolve pipeline)"]
        P2["Phase 2\nFetch execution + pipeline\nFind failed step"]
        P3{"Phase 3\nRoute"}
        P4["Phase 4\nPresent diagnosis"]
        P5{"Phase 5\nOffer fix?\n(files found + HIGH/MEDIUM conf)"}
        P6["Phase 6\nPresent diff\nWait for approval"]
        P7["Phase 7\nCleanup\n(always if diag_ran=true)"]
        P8["Phase 8\nWrap up"]
        P1 --> P2 --> P3
    end

    P3 -->|"action=build"| ANNOUNCE_B["Visible hand-off:\nPipeline: X / Execution: Y\nFailed step: build\nRouting to build handler…"]
    P3 -->|"action=buildWebTier\npipeline.type=WEB_TIER"| ANNOUNCE_W["Visible hand-off:\nPipeline: X / Execution: Y\nFailed step: buildWebTier\nRouting to web-tier handler…"]
    P3 -->|"action=codeQuality"| ANNOUNCE_Q["Visible hand-off:\nPipeline: X / Execution: Y\nFailed step: codeQuality\nRouting to code quality handler…"]
    P3 -->|"action=deploy\npipeline.type=CONFIG"| ANNOUNCE_C["Visible hand-off:\nPipeline: X / Execution: Y\nFailed step: deploy\nRouting to config-deploy handler…"]
    P3 -->|"any other step"| STOP["'I can't analyze {action}.\nContact Adobe Support.'"]

    ANNOUNCE_B -->|agent_task| BUILD
    ANNOUNCE_W -->|agent_task| WEBTIER
    ANNOUNCE_Q -->|agent_task| CODEQUALITY

    subgraph BUILD["aem-build-troubleshooter"]
        B1["Download step logs\n(download_step_logs.py\nvia execute_code)"]
        B2["Invoke diagnostician\n(agent_task)"]
        B3["Return structured findings\n+ diagnostician_ran: true"]
        B1 --> B2 --> B3
    end

    subgraph WEBTIER["aem-webtier-troubleshooter"]
        W1["Download step logs\n(download_step_logs.py\nvia execute_code)"]
        W2["Read web-tier guide\nScan logs for patterns\n(opt-in / forbidden / syntax / immutable)"]
        W3["Invoke diagnostician\nwith WEB-TIER context\n(agent_task)"]
        W4["Return structured findings\n+ diagnostician_ran: true\n+ error_phase + error_type"]
        W1 --> W2 --> W3 --> W4
    end

    subgraph CODEQUALITY["aem-codequality-troubleshooter"]
        Q1["Download code quality logs\n(download_codequality_logs.py\nvia execute_code)"]
        Q2["Parse logs\nFull-stack: SonarQube CSV\nWeb-tier: dispatcher validation"]
        Q3["Prioritize issues\nGenerate remediation guidance"]
        Q4["Return structured findings\n+ diagnostician_ran: false\n(CSV analysis only)"]
        Q1 --> Q2 --> Q3 --> Q4
    end

    ANNOUNCE_C -->|agent_task| CONFIG

    subgraph CONFIG["aem-config-deploy-troubleshooter"]
        C1["Download step logs\n(download_step_logs.py\nvia execute_code)"]
        C2["Read config guide\nScan logs for patterns\n(CDN / LogFwd / Maint / API)"]
        C3["Invoke diagnostician\nwith CONFIG context\n(agent_task)"]
        C4["Return structured findings\n+ diagnostician_ran: true\n+ config_kind + error_category"]
        C1 --> C2 --> C3 --> C4
    end

    B2 -->|agent_task| DIAG
    W3 -->|agent_task| DIAG
    C3 -->|agent_task| DIAG

    subgraph DIAG["aem-failure-diagnostician (fork)"]
        D1["Fetch repo URL (CM API)"]
        D2["Create temp PAT\nWrite /workspace/git_credentials.json"]
        D3["Clone failing commit"]
        D4["Scan logs + correlate with source\n(search_build_log.py)"]
        D5["Return evidence + affected files\n+ confidence + remediation"]
        D1 --> D2 --> D3 --> D4 --> D5
    end

    BUILD -->|findings| P4
    WEBTIER -->|findings| P4
    CODEQUALITY -->|findings| P4
    CONFIG -->|findings| P4
    P4 --> P5

    P5 -->|"no / LOW conf"| P7
    P5 -->|yes| FIX1

    subgraph FIX1["aem-fix-applier Mode 1 (fork)"]
        F1["Re-clone commit\nApply edits\nGenerate diff\n→ /workspace/proposed_fix.patch"]
    end

    FIX1 -->|diff| P6
    P6 -->|declined| P7
    P6 -->|approved| FIX2

    subgraph FIX2["aem-fix-applier Mode 2 (fork)"]
        F2["Re-clone\nApply patch\nCreate branch\ngit push"]
    end

    FIX2 --> P7

    subgraph FIX3["aem-fix-applier Mode 3 (fork)"]
        F3["Revoke PAT\nScrub git_credentials.json"]
    end

    P7 -->|agent_task| FIX3
    FIX3 --> P8
    STOP --> P8
    P8 --> U
```

## Skill roles

| Skill | Context | Can call agent_task | Talks to user |
|---|---|---|---|
| `aem-pipeline-troubleshooter` | orchestrator | yes | yes |
| `aem-build-troubleshooter` | orchestrator | yes | no |
| `aem-webtier-troubleshooter` | orchestrator | yes | no |
| `aem-codequality-troubleshooter` | orchestrator | yes | no |
| `aem-config-deploy-troubleshooter` | orchestrator | yes | no |
| `aem-failure-diagnostician` | fork | no | no |
| `aem-fix-applier` | fork | no | no |

## Cleanup invariant

`aem-fix-applier` Mode 3 runs on **every path** where `diagnostician_ran: true`:

```mermaid
flowchart LR
    DR{{"diagnostician_ran\n= true?"}}
    DR -->|yes| C3["Mode 3: Cleanup\n(always)"]
    DR -->|no| SKIP["skip cleanup\n(no PAT created)"]

    C3 --> paths["fix pushed ✓\nfix declined ✓\nno files found ✓\nerror path ✓"]
```

## Decision points

### "Multiple pipelines match the user's input"

Present all candidates with `<programName> / <pipelineName> (program <programId>, pipeline <pipelineId>)`. Ask the user which one. Do not guess.

### "User says it failed, API says it succeeded"

The API is authoritative. Report success and ask if they meant a different execution. Do not proceed.

### "Failed step is out of scope"

Apply the referral message. Do NOT dispatch any specialist — no PAT has been created, so `diagnostician_ran` is `false` and cleanup is skipped.

### "Specialist returns no identifiable affected files"

Present the evidence (specific log excerpts) to the user, do not offer a fix. If `diagnostician_ran: true`, cleanup still runs — the PAT was created during the specialist's diagnostician call.

### "Fix-applier reports the diff is empty"

The diagnosis named files that did not contain the indicated error. Tell the user the fix could not be applied and skip to cleanup.

### "Push fails with permission denied"

Report to the user with the `pat_prefix`, then run cleanup to revoke the PAT.

## Always-on invariants

- The orchestrator never reads `/workspace/git_credentials.json`.
- Every flow where `diagnostician_ran: true` ends with Mode 3 cleanup, no exceptions.
- Flows where `diagnostician_ran: false` skip cleanup — there is nothing to revoke.
- Log download (`service="cm_logs"`) always runs inside `execute_code` — never as a direct tool call.

## Adding a new step type

1. Create `skills/aem-<steptype>-troubleshooter/SKILL.md` following the `aem-build-troubleshooter` pattern.
2. Add one row to the routing table in `aem-pipeline-troubleshooter/SKILL.md` Phase 3.
3. Add the new skill to `aem-pipeline-troubleshooter` dependencies.
4. Add `evals/evals.json` to the new skill.

The orchestrator, diagnostician, and fixer are untouched.
