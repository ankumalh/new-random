# Full Migration Workflow

Migrates an AEM Maven project from Java 8/11 to Java 21.

## Table of Contents

- [Project Root](#project-root) — how the input flows through the workflow
- [Before You Start](#before-you-start) — JDK discovery, output buffer pattern
- [Migration Checklist](#migration-checklist) — 9-step progress tracker
- [Step 1: Detect Source Java Version](#step-1-detect-source-java-version)
- [Step 2: Initial Build (Source Java)](#step-2-initial-build-source-java)
- [Step 3: OpenRewrite Java Migration](#step-3-openrewrite-java-migration)
- [Step 4: POM Manipulations](#step-4-pom-manipulations)
- [Step 5: Set CloudManager Java Version](#step-5-set-cloudmanager-java-version)
- [Step 6: Pre-Mockito Build (Java 21)](#step-6-pre-mockito-build-java-21)
- [Step 7: OpenRewrite Mockito Migration](#step-7-openrewrite-mockito-migration)
- [Step 8: Final Build (Java 21)](#step-8-final-build-java-21)
- [Step 9: Generate Report](#step-9-generate-report)

## Project Root

The orchestrator supplies `project_root` in the invocation prompt. It is either
`/workspace/.repo` (Cloud Manager checkout produced by `aem-code-fetcher`) or a
user-supplied local path. Use `project_root` as the working directory for all
Maven commands and as the `--project-path` argument to all scripts.

All bundled resources live under `${AGENT_SKILL_DIR}/`:

- Recipes: `${AGENT_SKILL_DIR}/recipes/`
- Scripts: `${AGENT_SKILL_DIR}/scripts/`
- Configs: `${AGENT_SKILL_DIR}/configs/`

## Before You Start

- The project must have a `pom.xml` at `project_root`.
- Maven third-party dependencies may already be cached in `~/.m2/`, but reactor
  artifacts (the project's own modules) are NOT guaranteed — Step 2 handles this.

### JDK Setup

Discover available JDKs at runtime — do NOT hardcode paths:

```bash
ls /usr/lib/jvm/ 2>/dev/null
```

Set variables based on what you find. Look for directories containing `8`, `11`,
and `21` in their names:

```bash
JAVA8_HOME=$(ls -d /usr/lib/jvm/*8* 2>/dev/null | head -1)
JAVA11_HOME=$(ls -d /usr/lib/jvm/*11* 2>/dev/null | head -1)
JAVA21_HOME=$(ls -d /usr/lib/jvm/*21* 2>/dev/null | head -1)
```

Verify each JDK exists before using it. If any required JDK (8, 11, or 21) is
not found, STOP and report:

> Required JDK not found under `/usr/lib/jvm/`. Migration cannot proceed.

See [../reference/prerequisites.md](../reference/prerequisites.md) for the full
prerequisite list.

**CRITICAL — JDK switching**: When running any Maven command with a specific
JDK, you MUST use `export` to set BOTH `JAVA_HOME` and `PATH` in the same shell
invocation. Do NOT use the `env VAR=value` prefix pattern — it does not
reliably propagate to Maven's subprocess. Always use this pattern:

```bash
export JAVA_HOME=/usr/lib/jvm/<jdk-dir> && export PATH=$JAVA_HOME/bin:$PATH && java -version && mvn ...
```

After every `export JAVA_HOME=...`, run `java -version` to verify the correct
JDK is active before running Maven.

### Maven Output Size Limit

**CRITICAL**: Maven and OpenRewrite commands produce very verbose output that
can exceed the tool output buffer limit (1 MB). To prevent crashes, **every
Maven command** must redirect output to a log file and only return the tail.
Use this pattern for ALL `mvn` commands:

```bash
export JAVA_HOME=<JDK_PATH> && export PATH=$JAVA_HOME/bin:$PATH && java -version && \
mvn <args> > /tmp/mvn-lts.log 2>&1; \
MVN_EXIT=$?; \
echo "=== Maven exit code: $MVN_EXIT ==="; \
tail -150 /tmp/mvn-lts.log; \
exit $MVN_EXIT
```

Full output is saved to `/tmp/mvn-lts.log` (available for later inspection),
the exit code is printed, the last 150 lines (which always contain BUILD
SUCCESS/FAILURE plus any error summaries) are shown, and the exit code is
preserved. If you need to see earlier output, read `/tmp/mvn-lts.log` in a
separate command.

## Migration Checklist

```
Migration Progress:
- [ ] Step 1: Detect source Java version
- [ ] Step 2: Initial build (source Java) — populate reactor artifacts in .m2
- [ ] Step 3: OpenRewrite Java migration
- [ ] Step 4: POM manipulations
- [ ] Step 5: Set CloudManager Java version to 21
- [ ] Step 6: Pre-Mockito build (Java 21)
- [ ] Step 7: OpenRewrite Mockito migration
- [ ] Step 8: Final build (Java 21)
- [ ] Step 9: Generate migration report
```

## Important: How Build Steps Relate

Steps 2, 6, and 8 are all build steps. Steps 2 and 6 attempt an incremental
`mvn install` first (falling back to `clean install` on failure), while Step 8
always runs a fresh `clean install`. Do NOT carry forward module skips or
assumptions between build steps, because migrations in between may fix
previously broken modules:

- **Step 6** (Java 21) → Step 7 runs Mockito migration → modules may be fixed
- **Step 8** (final) → captures the true state of everything

Always attempt the **full project build** at each build step. If a module
fails, read the error and fix it in context — don't skip it just because it
failed earlier.

---

## Step 1: Detect Source Java Version

Determine the project's current Java version. Check in this order:

### 1a. Check `.cloudmanager/java-version` file

```bash
cat "$project_root/.cloudmanager/java-version" 2>/dev/null
```

If the file exists and contains `8` or `11` → use that as `SOURCE_JAVA_VERSION`.

### 1b. Check `maven-compiler-plugin` in root `pom.xml`

Look for `<source>`, `<target>`, or `<release>` in the `maven-compiler-plugin`
configuration in `$project_root/pom.xml`. Also check `<properties>` for
`maven.compiler.source` or `maven.compiler.target`.

Common values: `1.8` or `8` → Java 8. `11` → Java 11.

### 1c. Set version variables

```
SOURCE_JAVA_VERSION = detected version (8 or 11)
SOURCE_JAVA_HOME    = $JAVA8_HOME (if 8) or $JAVA11_HOME (if 11)
TARGET_JAVA_VERSION = 21
TARGET_JAVA_HOME    = $JAVA21_HOME
```

**If detected version is 21 or higher**: STOP. Return the Step 9 report with
status `SKIPPED — already on Java 21+`. Do not run any subsequent steps.

**If detected version is NOT 8 or 11**: Default to 8. Add a warning to the
report: "Unsupported source version detected, defaulting to Java 8."

---

## Step 2: Initial Build (Source Java)

Build the project with the source Java version to populate reactor artifacts in
`~/.m2/repository`. This is **critical** for multi-module projects: aggregator
modules (e.g., `*.all`) embed sibling artifacts (ZIPs, JARs). Without a prior
`mvn install`, OpenRewrite will fail to resolve these internal dependencies and
produce **zero source changes**.

This step first attempts an incremental build (`mvn install` without `clean`)
to leverage the pre-populated Maven cache. If it fails, it automatically falls
back to a full `mvn clean install`.

Run this from `project_root`:

```bash
cd "$project_root" && \
export JAVA_HOME=<SOURCE_JAVA_HOME_PATH> && \
export PATH=$JAVA_HOME/bin:$PATH && \
java -version && \
echo "=== Attempting incremental build (no clean) ===" && \
mvn install \
  -DskipTests \
  -DskipFrontend=true \
  -Dassembly.skipAssembly=true \
  -Dcheckstyle.skip=true \
  -Dvault.skipValidation=true \
  -Dsling.install.skip=true \
  -Dexec.skip=true \
  -Dpackage.skip=true \
  -Dosgi.bundle.status.skip=true \
  -Djacoco.skip=true \
  > /tmp/mvn-lts.log 2>&1; \
MVN_EXIT=$?; \
if [ $MVN_EXIT -ne 0 ]; then \
  echo "=== Incremental build failed (exit $MVN_EXIT). Falling back to clean install ===" && \
  tail -30 /tmp/mvn-lts.log && \
  mvn clean install \
    -Dmaven.clean.failOnError=false \
    -DskipTests \
    -DskipFrontend=true \
    -Dassembly.skipAssembly=true \
    -Dcheckstyle.skip=true \
    -Dvault.skipValidation=true \
    -Dsling.install.skip=true \
    -Dexec.skip=true \
    -Dpackage.skip=true \
    -Dosgi.bundle.status.skip=true \
    -Djacoco.skip=true \
    > /tmp/mvn-lts.log 2>&1; \
  MVN_EXIT=$?; \
fi; \
echo "=== Maven exit code: $MVN_EXIT ==="; \
tail -150 /tmp/mvn-lts.log; \
exit $MVN_EXIT
```

Replace `<SOURCE_JAVA_HOME_PATH>` with `$JAVA8_HOME` or `$JAVA11_HOME`.

**If exit code = 0**: Proceed to Step 3.

**If exit code != 0**: Read the build error output and fix if possible:

- **Dependency resolution failures** (401/403, missing artifacts):
  - Customer-specific/private dependency → STOP. Report: "Missing customer-specific dependencies that require manual intervention."
  - Public library auth failure → STOP. Report: "Dependency auth failure — customer's Maven settings need to be fixed manually."
  - Outdated version that can't be resolved → run `python3 ${AGENT_SKILL_DIR}/scripts/migrate_dependency_versions.py --project-path "$project_root" --config ${AGENT_SKILL_DIR}/configs/dependency-migration.json` to apply known upgrades, or edit the version in the POM directly
- **Infrastructure issues** (connection refused, network errors) → STOP
- **Compilation errors** → apply minimal fixes ([../reference/build-fix-constraints.md](../reference/build-fix-constraints.md)) and re-run
- Retry up to 3 times total

**If still failing after 3 attempts**: STOP. Generate the Step 9 report with
status `FAILED` and a note that the initial build could not be fixed
automatically.

---

## Step 3: OpenRewrite Java Migration

Run the OpenRewrite Java upgrade recipe. Use JDK 11 — it can parse both Java 8
and 11 source.

See [../reference/openrewrite-commands.md](../reference/openrewrite-commands.md)
for command details.

```bash
cd "$project_root" && \
export JAVA_HOME=<JAVA11_HOME_PATH> && \
export PATH=$JAVA_HOME/bin:$PATH && \
java -version && \
mvn org.openrewrite.maven:rewrite-maven-plugin:6.19.0:run \
  -Drewrite.recipeArtifactCoordinates=org.openrewrite.recipe:rewrite-migrate-java:3.18.0 \
  -Drewrite.configLocation=${AGENT_SKILL_DIR}/recipes/java_upgrade.yml \
  -Drewrite.activeRecipes=com.org.adobe.JavaUpgrade \
  -DskipFrontend=true \
  -Dassembly.skipAssembly=true \
  -Dvault.skipValidation=true \
  -Dcheckstyle.skip=true \
  -Djacoco.skip=true \
  -Dbnd.skip=true \
  -Dsling.install.skip=true \
  -Dexec.skip=true \
  > /tmp/mvn-lts.log 2>&1; \
MVN_EXIT=$?; \
echo "=== Maven exit code: $MVN_EXIT ==="; \
tail -150 /tmp/mvn-lts.log; \
exit $MVN_EXIT
```

Replace `<JAVA11_HOME_PATH>` with the actual JDK 11 path discovered in JDK
Setup. Full output is at `/tmp/mvn-lts.log` if you need earlier lines.

**If exit code = 0**: Proceed to Step 4.

**If exit code != 0**: Read the error output and fix if possible:

- **POM parsing errors** (malformed XML): Fix the XML in the failing `pom.xml` and re-run
- **Dependency resolution failures**: Fix the dependency (version, repo access) and re-run
- **Recipe artifact download failures**: Network issue downloading OpenRewrite plugin — retry
- **JDK compatibility issues**: If the error suggests JDK 11 can't compile the source (old toolchain configs, JDK-specific API issues) and `SOURCE_JAVA_VERSION` is 8, re-run with the JDK 8 path instead

Retry up to 2 times.

**If still failing**: STOP. Generate the Step 9 report with status `FAILED`
and the OpenRewrite error message.

---

## Step 4: POM Manipulations

Run the Python POM manipulation scripts. These handle changes OpenRewrite
cannot. See
[../reference/pom-manipulation-rules.md](../reference/pom-manipulation-rules.md)
for details on what each does.

### 4a. Plugin configurations + SCR removal + classifier migration

```bash
python3 ${AGENT_SKILL_DIR}/scripts/migrate_plugins.py \
  --project-path "$project_root" \
  --plugin-config ${AGENT_SKILL_DIR}/configs/plugin-configuration.json \
  --classifier-config ${AGENT_SKILL_DIR}/configs/dependency-classifier-migration.json
```

### 4b. FileVault embedded groupId fix

```bash
python3 ${AGENT_SKILL_DIR}/scripts/migrate_filevault.py \
  --project-path "$project_root" \
  --artifact-prefix "aem-groovy-console" \
  --new-group-id "be.orbinson.aem"
```

**If any script fails**: Read the error output. If it's a parsing issue with a
specific `pom.xml`, fix the XML and re-run the script. If it's a "no matching
dependencies found" style message, that's expected for projects that don't use
those features — proceed to Step 5.

---

## Step 5: Set CloudManager Java Version

Create or update `.cloudmanager/java-version` to declare Java 21:

```bash
mkdir -p "$project_root/.cloudmanager" && \
echo "21" > "$project_root/.cloudmanager/java-version"
```

---

## Step 6: Pre-Mockito Build (Java 21)

Build the project with Java 21 to verify the Java migration succeeded. This
catches issues that OpenRewrite and POM scripts did not handle.

This step attempts an incremental build first, falling back to a clean build if
stale target state causes errors.

```bash
cd "$project_root" && \
export JAVA_HOME=<JAVA21_HOME_PATH> && \
export PATH=$JAVA_HOME/bin:$PATH && \
java -version && \
echo "=== Attempting incremental build (no clean) ===" && \
mvn install \
  -DskipTests \
  -DskipFrontend=true \
  -Dassembly.skipAssembly=true \
  -Dcheckstyle.skip=true \
  -Dvault.skipValidation=true \
  -Dsling.install.skip=true \
  -Dexec.skip=true \
  -Dpackage.skip=true \
  -Dosgi.bundle.status.skip=true \
  -Djacoco.skip=true \
  > /tmp/mvn-lts.log 2>&1; \
MVN_EXIT=$?; \
if [ $MVN_EXIT -ne 0 ]; then \
  echo "=== Incremental build failed (exit $MVN_EXIT). Falling back to clean install ===" && \
  tail -30 /tmp/mvn-lts.log && \
  mvn clean install \
    -Dmaven.clean.failOnError=false \
    -DskipTests \
    -DskipFrontend=true \
    -Dassembly.skipAssembly=true \
    -Dcheckstyle.skip=true \
    -Dvault.skipValidation=true \
    -Dsling.install.skip=true \
    -Dexec.skip=true \
    -Dpackage.skip=true \
    -Dosgi.bundle.status.skip=true \
    -Djacoco.skip=true \
    > /tmp/mvn-lts.log 2>&1; \
  MVN_EXIT=$?; \
fi; \
echo "=== Maven exit code: $MVN_EXIT ==="; \
tail -150 /tmp/mvn-lts.log; \
exit $MVN_EXIT
```

**If exit code = 0**: Proceed to Step 7.

**If exit code != 0**: Fix the Java 21 build errors. Read `/tmp/mvn-lts.log` to
find the specific compilation errors. Read
[../reference/build-fix-constraints.md](../reference/build-fix-constraints.md)
for the rules.

Key points for Java 21 build fixes:
- These are typically Java API changes that OpenRewrite missed
- Check for **unsupported AEM packages** first → STOP if found
- Only modify files in modules that have compilation errors
- Do NOT modify pom.xml dependency versions (except adding missing ones)
- Add `// Fixed by Transpiler AI` above every code change
- Re-run the build after fixes
- Retry up to 3 times total

**If still failing after 3 attempts**: Generate the Step 9 report with status
`FAILED` and a note about the Java 21 build.

---

## Step 7: OpenRewrite Mockito Migration

Run the Mockito upgrade recipe. Use JDK 21 since the project is already
migrated.

```bash
cd "$project_root" && \
export JAVA_HOME=<JAVA21_HOME_PATH> && \
export PATH=$JAVA_HOME/bin:$PATH && \
java -version && \
mvn org.openrewrite.maven:rewrite-maven-plugin:6.19.0:run \
  -Drewrite.recipeArtifactCoordinates=org.openrewrite.recipe:rewrite-testing-frameworks:3.18.0 \
  -Drewrite.configLocation=${AGENT_SKILL_DIR}/recipes/mockito_upgrade.yml \
  -Drewrite.activeRecipes=com.org.adobe.MockitoUpgrade \
  -DskipFrontend=true \
  -Dassembly.skipAssembly=true \
  -Dvault.skipValidation=true \
  -Dcheckstyle.skip=true \
  -Djacoco.skip=true \
  -Dbnd.skip=true \
  -Dsling.install.skip=true \
  -Dexec.skip=true \
  > /tmp/mvn-lts.log 2>&1; \
MVN_EXIT=$?; \
echo "=== Maven exit code: $MVN_EXIT ==="; \
tail -150 /tmp/mvn-lts.log; \
exit $MVN_EXIT
```

**If exit code = 0**: Proceed to Step 8.

**If exit code != 0**: Read the error output. If it's a fixable issue
(malformed XML, dependency resolution), fix it and re-run once. If it's a
fundamental incompatibility or the project doesn't use Mockito, proceed to
Step 8 — Mockito migration failure is non-fatal. Record a warning in the
report.

---

## Step 8: Final Build (Java 21)

Build the project one last time to verify everything compiles after all
migrations. This step always runs `clean install` (no incremental fallback) to
ensure the final verification is definitive.

```bash
cd "$project_root" && \
export JAVA_HOME=<JAVA21_HOME_PATH> && \
export PATH=$JAVA_HOME/bin:$PATH && \
java -version && \
mvn clean install \
  -Dmaven.clean.failOnError=false \
  -DskipTests \
  -DskipFrontend=true \
  -Dassembly.skipAssembly=true \
  -Dcheckstyle.skip=true \
  -Dvault.skipValidation=true \
  -Dsling.install.skip=true \
  -Dexec.skip=true \
  -Dpackage.skip=true \
  -Dosgi.bundle.status.skip=true \
  > /tmp/mvn-lts.log 2>&1; \
MVN_EXIT=$?; \
echo "=== Maven exit code: $MVN_EXIT ==="; \
tail -150 /tmp/mvn-lts.log; \
exit $MVN_EXIT
```

**If exit code = 0**: Proceed to Step 9. Final build `SUCCESS`.

**If exit code != 0**: Fix the build errors (same constraints as Step 6). Read
`/tmp/mvn-lts.log` for full error details. Retry up to 3 times total.

**If still failing after 3 attempts**: Proceed to Step 9 with final build
status `FAILED` — the report captures partial progress.

---

## Step 9: Generate Report

This is MANDATORY. Always return a structured migration report to the
orchestrator — including on partial-failure paths and the "already on Java 21+"
short-circuit path.

### 9a. Review the changes

```bash
cd "$project_root" && git diff --stat
```

This shows all files modified during migration. Review to confirm:

- Java source files have API upgrades
- `pom.xml` files have version/plugin changes
- `.cloudmanager/java-version` is set to 21
- No unexpected files were modified

### 9b. Print the migration report

Return this block to the orchestrator as the final assistant message:

```markdown
## LTS Migration Report

**Scan root:** <project_root>
**Date:** <today>
**Source Java version:** <8 | 11 | unknown>
**Target Java version:** 21
**Final build status:** <SUCCESS | FAILED | SKIPPED — already on Java 21+>

### Summary
> One-sentence outcome. Example: "Migrated project from Java 8 to Java 21 using
> OpenRewrite Java + Mockito recipes and POM manipulation scripts. Final Java 21
> build passed."

### Steps Completed
- [x] Step 1: Source Java version detected — Java <8|11>
- [x] Step 2: Initial build (source Java) — PASSED / FAILED
- [x] Step 3: OpenRewrite Java migration — PASSED / FAILED
- [x] Step 4: POM manipulations — plugins/filevault
- [x] Step 5: CloudManager Java version → 21
- [x] Step 6: Pre-Mockito build (Java 21) — PASSED / FAILED
- [x] Step 7: OpenRewrite Mockito migration — PASSED / FAILED / SKIPPED
- [x] Step 8: Final build (Java 21) — PASSED / FAILED
- [x] Step 9: Report generated

### Files Modified
<list from `git diff --stat`>

### AI Fixes Applied
| File | Line | Change |
|---|---|---|
| core/src/Foo.java | 12 | `URL(...)` → `URI.create(...).toURL()` |

Only include entries you added yourself — OpenRewrite changes are captured
elsewhere in the diff.

### Manual Action Required

Only list items that require design decisions or that the AI could not fix
within its constraints. If there are no items, write "None".

### Errors
<list of errors encountered, or "None">

### Warnings
<list of warnings — e.g. "Mockito migration skipped — project has no Mockito
dependencies", "Unsupported source version detected, defaulted to Java 8" —
or "None">

### Next Steps
1. Review the diff for the CloudManager Java version bump and OpenRewrite changes.
2. Trigger a Cloud Manager pipeline against the migrated branch to validate.
3. Run `mvn test` locally to verify no behavioral regressions before merging.
```

---

## Summary

When the workflow completes, the working directory at `project_root` contains:

1. **OpenRewrite Java changes**: Java 8/11 → 21 API upgrades, plugin updates, dependency version bumps
2. **POM manipulation changes**: Compiler plugin config, SCR removal, `apis` classifier addition, FileVault fix
3. **CloudManager config**: `.cloudmanager/java-version` set to 21
4. **OpenRewrite Mockito changes**: Mockito 1 → 5 API upgrades (if applicable)
5. **AI fixes**: Compilation errors that OpenRewrite could not handle (marked with `// Fixed by Transpiler AI`)

The report is returned inline to the orchestrator — no `result.json` is written.
