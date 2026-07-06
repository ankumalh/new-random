# Build Fix Constraints

Rules you MUST follow when fixing build errors during the LTS migration.

## Unsupported Packages — HARD STOP

Before attempting ANY fix, check if errors reference these packages:

- `com.adobe.cq.commerce.*`
- `com.adobe.cq.social.*`
- `com.adobe.granite.social.*`
- `com.adobe.cq.screens.*`

**If ANY error requires these packages: STOP the entire migration immediately.**
Return the Step 9 report with:

> **Errors**: Project uses unsupported AEM packages (Commerce/Social/Screens).
> Migration cannot proceed.

Do NOT:
- Add these packages to `pom.xml`
- Try to find alternatives
- Attempt any workaround

## `javax` vs `jakarta` — NEVER Migrate

AEM 6.5 LTS uses the **`javax`** namespace. The AEM `uber-jar` ships `javax.*`
APIs.

**NEVER replace `javax.*` imports with `jakarta.*`** — this will break the
build.

If you see `javax` import errors, fix them by adding the correct `javax`
dependency to `pom.xml`, NOT by changing the import to `jakarta`.

## What You CAN Fix

- Compilation errors caused by Java API changes (8/11 → 21)
- Missing imports due to removed/relocated Java APIs
- Deprecated API usage that no longer compiles
- Missing dependencies that need to be added to `pom.xml`
- Type inference issues from the stricter Java 21 compiler

## What You CANNOT Modify

- README files
- `.gitignore`, `Dockerfile`, `docker-compose.yml`
- Configuration files (`settings.xml`, `toolchains.xml`)
- Build scripts (`build.sh`, deploy scripts)
- Test data files
- Business logic in working code
- AEM component structure
- Spring/OSGi configurations (unless directly blocking compilation)

## Change Attribution

Add this comment above EVERY code change you make:

```java
// Fixed by Transpiler AI
```

For XML/POM changes:

```xml
<!-- Fixed by Transpiler AI -->
```

This distinguishes agent fixes from OpenRewrite changes in the final diff.

## Initial Build — Extra Rules

When fixing the initial build (Step 2, source Java, before any migration):

1. **Missing customer-specific dependencies** (private groupId, internal library):
   STOP. Return Step 9 report noting "Missing customer-specific dependencies
   that require manual intervention."

2. **Public library auth failures** (401/403 but library exists on Maven Central):
   STOP. Return Step 9 report noting "Dependency auth failure — customer's Maven
   settings need to be fixed manually."

3. **Infrastructure issues** (connection refused, network errors without a
   specific artifact): STOP. Return Step 9 report noting the network issue.

## Build Fix Iteration Pattern

1. Run the build command
2. If exit code = 0 → SUCCESS, move on
3. If exit code != 0 → read the error output (`/tmp/mvn-lts.log` for full log)
4. Check for unsupported packages → if found, STOP
5. Identify the first failing module (fix root cause first)
6. Apply minimal fixes to resolve compilation errors — one module at a time
7. Re-run the build
8. Repeat up to 3 times total per build step
9. If still failing after 3 attempts → generate the Step 9 report with build
   status `FAILED` and stop
