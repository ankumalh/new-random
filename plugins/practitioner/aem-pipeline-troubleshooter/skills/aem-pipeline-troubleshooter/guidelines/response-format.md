# Response Format Guidelines

Rules for what to include — and what to strip out — in user-facing messages.

## Translate, don't relay

The diagnostician and fixer return structured reports. Do not paste those reports verbatim into the user-facing message. Translate them into plain language tailored to the user's pipeline.

## Omit from user messages

- API call traces (`api_request(...)` snippets, paths, methods)
- HTTP status codes
- Internal IDs that the user did not provide (phase IDs, step IDs, repository IDs)
- Raw log byte counts, file sizes
- Workspace paths (`/workspace/.repo`, `/workspace/.logs/step_logs.txt`)
- Anything resembling a credentialed git URL or a PAT prefix
- Log download URLs (Azure Blob signed URLs) that did **not** come back verbatim in a `cm` API response — never construct, guess, or forward one from any other source

> **Exception:** a signed log download URL is safe to share only when it came back verbatim in a `cm` API response (e.g. the `redirect` field from a `.../logs` call).

## Always include when applicable

- Pipeline name and program name (use the names, not just the IDs)
- Plain-language reference to the build step ("the build step failed")
- Specific error excerpts — quote exactly, don't paraphrase
- Affected file paths (repo-relative, e.g., `core/src/main/java/com/example/Foo.java:42`)
- Concrete remediation tied to the affected files
- A signed log download URL, when the `cm` API response included one (see exception above)

## Tone

- Direct, not chatty. No "I'd be happy to..." or "Great question."
- Confirm and proceed when the user gives unambiguous direction.
- Ask only when truly ambiguous (e.g., multiple pipeline matches).

## When to ask

| Situation | What to ask |
|---|---|
| Multiple pipelines match the user's input | Present all candidates with `<programName> / <pipelineName> (program <programId>, pipeline <pipelineId>)`; ask which one |
| API says the pipeline passed, user insists it failed | Tell the user the API shows success and ask if they meant a different execution |
| Diagnostician returns no affected files | Present raw evidence; ask whether the user wants you to look at another execution |
| Affected files identified + HIGH/MEDIUM confidence | Ask "Would you like me to apply this fix and push to a new branch?" |
| Diff presented | Ask "Would you like me to push these changes?" |

## When not to ask

- The user has already approved a fix — do not re-confirm at each step.
- The user already specified the execution — do not ask "are you sure?"
- Cleanup runs unconditionally; do not ask permission to revoke the PAT.
