# Full Migration Workflow

> **TEMPORARY — SKIP MAVEN BUILDS**
> Steps 2, 4, 6, and 6b are disabled for this run. Do not execute any `mvn` command.
> - Step 2 (Initial Build): skip — treat as passed.
> - Step 4 (Post-Transformation Build): skip — treat as passed.
> - Step 6 (Final Build Verification): skip — mark status as `SKIPPED`.
> - Step 6b (Build Analyzer Validation): skip — mark status as `SKIPPED`.
> Remove this block to restore normal build behaviour.

Migrates an AEM project away from deprecated and removed APIs to comply with
AEM as a Cloud Service enforcement requirements.

## Table of Contents

- [Before You Start](#before-you-start) — JDK setup, Maven wrapper, output buffer pattern
- [Migration Checklist](#migration-checklist) — 7-step progress tracker
- [Step 1: Pre-flight Scan](#step-1-pre-flight-scan) — determine scope, scan imports/deps/OSGi
- [Step 2: Initial Build](#step-2-initial-build-baseline) — verify baseline before any changes
- [Step 3: Automated Transformations](#step-3-apply-automated-transformations) — run 3 Python scripts
- [Step 4: Post-Transformation Build](#step-4-post-transformation-build) — catch script-introduced breaks
- [Step 5: AI-Assisted Fixes](#step-5-ai-assisted-code-fixes) — fix residual compilation errors
- [Step 6: Final Build](#step-6-final-build-verification) — confirm everything compiles
- [Step 6b: Build Analyzer](#step-6b-build-analyzer-validation) — aemanalyser-maven-plugin
- [Step 7: Generate Report](#step-7-generate-report) — mandatory structured output

## Project Root

The orchestrator supplies `project_root` in the invocation prompt. It is either
`/workspace/.repo` (Cloud Manager checkout produced by `aem-code-fetcher`) or a
user-supplied local path. Use `project_root` as the `--project-path` argument to
all scripts and as the working directory for all Maven commands.

All bundled scripts live under `${AGENT_SKILL_DIR}/scripts/`.

## Before You Start

- The project must compile successfully before migration begins.
- Run all commands with `project_root` as the working directory.
- Maven dependencies should be resolvable (network access to Maven Central or internal repos).

### JDK Setup

Discover the available JDK at runtime:

```bash
java -version 2>&1
mvn --version 2>&1 | head -5
```

If the project uses a Maven wrapper, prefer it:

```bash
[ -f ./mvnw ] && ./mvnw --version 2>&1 | head -5
```

Set the Maven command variable:

```
MVN_CMD = "./mvnw" if mvnw exists, otherwise "mvn"
```

### Maven Output Size Limit

**CRITICAL**: Maven commands produce very verbose output that can exceed the tool output buffer limit (1 MB). To prevent crashes, **every Maven command** must redirect output to a log file and only return the tail. Use this pattern for ALL `mvn` commands:

```bash
$MVN_CMD <args> > /tmp/mvn-aem-codeveloper.log 2>&1; \
MVN_EXIT=$?; \
echo "=== Maven exit code: $MVN_EXIT ==="; \
tail -150 /tmp/mvn-aem-codeveloper.log; \
exit $MVN_EXIT
```

Full output is always available in `/tmp/mvn-aem-codeveloper.log` for later inspection.

## Migration Checklist

```
Migration Progress:
- [ ] Step 1: Pre-flight scan (detect deprecated APIs)
- [ ] Step 2: Initial build (verify project compiles before changes)
- [ ] Step 3: Apply automated transformations (scripts)
- [ ] Step 4: Post-transformation build (verify scripts didn't break anything)
- [ ] Step 5: AI-assisted code fixes (fix what scripts couldn't handle)
- [ ] Step 6: Final build verification
- [ ] Step 6b: Build Analyzer Maven Plugin validation
- [ ] Step 7: Generate report
```

## Important: How Build Steps Relate

Steps 2, 4, and 6 are build steps. Step 2 verifies the project compiles before any changes.
Step 4 catches breakage introduced by the automated scripts. Step 6 is the final verification
after AI-assisted fixes. Do NOT carry forward module skips or assumptions between build steps,
because transformations and fixes in between may change which modules compile:

- **Step 3** (scripts) → may fix some modules but break others (e.g., import rename without matching API change)
- **Step 5** (AI fixes) → resolves compilation errors from Step 4
- **Step 6** (final) → captures the true state of everything

Always attempt the **full project build** at each build step.

## Available Scripts

The `scripts/` directory contains Python tools:

| Script | When to use |
|--------|-------------|
| `migrate_deprecated_imports.py` | Step 3a — always run (Java import replacements) |
| `migrate_deprecated_dependencies.py` | Step 3b — always run (pom.xml dependency updates) |
| `remove_unmodifiable_osgi_configs.py` | Step 3c — always run (remove ineffective OSGi configs) |

These scripts encode domain-specific transformation logic. Run them via:
`python3 ${AGENT_SKILL_DIR}/scripts/<script> --help` for usage.

---

## Step 1: Pre-flight Scan

Scan the codebase for all deprecated API usage before making any changes.
This establishes the baseline and determines the scope of work.

### 1a. Determine active enforcement scope

Get today's date:

```bash
python3 -c "from datetime import date; print(date.today())"
```

Only scan for and fix APIs whose enforcement deadline has **already passed** as of today.
Skip anything with a future deadline — the scripts enforce this automatically, but the scan
should match so findings accurately reflect what will be changed.

The full API inventory with deadlines is in [deprecation-reference.md](../reference/deprecation-reference.md).
For each entry, compare its enforcement date to today:

| API / Package | Enforcement date | Include if today >= |
|---|---|---|
| `org.apache.sling.commons.auth.*` | Already enforced | Always |
| `org.eclipse.jetty.*` | Already enforced | Always |
| `com.mongodb.*` | Already enforced | Always |
| `org.apache.abdera.*` | Already enforced | Always |
| `org.apache.felix.http.whiteboard` | Already enforced | Always |
| `ch.qos.logback.*` | Already enforced | Always |
| `org.slf4j.spi` / `org.slf4j.event` | Already enforced | Always |
| `org.apache.log4j.*` | Already enforced | Always |
| `com.google.common.*` (Guava) | Already enforced | Always |
| `org.apache.cocoon.xml.*` | Already enforced | Always |
| `org.apache.felix.webconsole.*` | Already enforced | Always |
| `com.drew.*` | Already enforced | Always |
| `org.apache.jackrabbit.oak.plugins.memory` | Already enforced | Always |
| `com.adobe.granite.xss.*` | 2027-03-31 | today >= 2027-03-31 |
| `com.day.cq.xss.*` | 2027-03-31 | today >= 2027-03-31 |
| `com.github.jknack:handlebars` | 2027-03-31 | today >= 2027-03-31 |
| `org.apache.tika.*` | 2027-03-31 | today >= 2027-03-31 |
| `org.bson.*` | 2027-03-31 | today >= 2027-03-31 |
| `org.apache.jackrabbit.oak.plugins.blob*` | 2027-03-31 | today >= 2027-03-31 |
| `com.day.cq.contentsync.handler.util` | 2027-03-31 | today >= 2027-03-31 |
| `com.day.cq.mailer.commons` | 2027-03-31 | today >= 2027-03-31 |
| `com.adobe.granite.httpcache.api` | 2027-03-31 | today >= 2027-03-31 |
| `org.apache.jackrabbit.webdav.client.methods` | 2027-03-31 | today >= 2027-03-31 |
| `org.apache.commons.fileupload.*` | 2027-03-31 | today >= 2027-03-31 |
| `com.adobe.cq.smartcontent` | 2027-03-31 | today >= 2027-03-31 |
| `opennlp.tools.*` | 2027-03-31 | today >= 2027-03-31 |
| `com.day.cq.commons.predicate` | 2027-03-31 | today >= 2027-03-31 |
| `org.apache.commons.lang` (v2) | 2027-12-31 | today >= 2027-12-31 |
| `org.apache.commons.collections` (v3) | 2027-12-31 | today >= 2027-12-31 |
| `org.json` | 2027-12-31 | today >= 2027-12-31 |
| `org.apache.sling.runmode` | 2027-12-31 | today >= 2027-12-31 |
| `org.apache.sling.commons.json.*` | 2027-12-31 | today >= 2027-12-31 |

Print the active scope before scanning:
```
Active enforcement scope (today: YYYY-MM-DD):
  Already enforced: [list APIs]
  Deadline passed:  [list APIs whose deadline_iso <= today]
  Skipped (future): [list APIs whose deadline_iso > today]
```

### 1b. Scan Java imports

Search for each **active** deprecated package across all `.java` files under
`$project_root`. Only search for APIs in the active enforcement scope from Step 1a.

Always scan (already enforced):
```bash
grep -rn 'import org\.apache\.sling\.commons\.auth'          "$project_root" --include='*.java' || true
grep -rn 'import org\.eclipse\.jetty\.'                      "$project_root" --include='*.java' || true
grep -rn 'import com\.mongodb\.'                             "$project_root" --include='*.java' || true
grep -rn 'import org\.apache\.abdera\.'                      "$project_root" --include='*.java' || true
grep -rn 'import org\.apache\.felix\.http\.whiteboard'       "$project_root" --include='*.java' || true
grep -rn 'import ch\.qos\.logback\.'                         "$project_root" --include='*.java' || true
grep -rn 'import org\.slf4j\.spi\.'                          "$project_root" --include='*.java' || true
grep -rn 'import org\.slf4j\.event\.'                        "$project_root" --include='*.java' || true
grep -rn 'import org\.apache\.log4j\.'                       "$project_root" --include='*.java' || true
grep -rn 'import com\.google\.common\.'                      "$project_root" --include='*.java' || true
grep -rn 'import org\.apache\.cocoon\.xml\.'                 "$project_root" --include='*.java' || true
grep -rn 'import org\.apache\.felix\.webconsole\.'           "$project_root" --include='*.java' || true
grep -rn 'import com\.drew\.'                                "$project_root" --include='*.java' || true
grep -rn 'import org\.apache\.jackrabbit\.oak\.plugins\.memory' "$project_root" --include='*.java' || true
```

Only scan if today >= 2027-03-31:
```bash
grep -rn 'import com\.adobe\.granite\.xss'                         "$project_root" --include='*.java' || true
grep -rn 'import com\.day\.cq\.xss\.'                              "$project_root" --include='*.java' || true
grep -rn 'import com\.github\.jknack\.handlebars\.'                "$project_root" --include='*.java' || true
grep -rn 'import org\.apache\.tika\.'                              "$project_root" --include='*.java' || true
grep -rn 'import org\.bson\.'                                      "$project_root" --include='*.java' || true
grep -rn 'import org\.apache\.jackrabbit\.oak\.plugins\.blob'      "$project_root" --include='*.java' || true
grep -rn 'import com\.day\.cq\.contentsync\.handler\.util'         "$project_root" --include='*.java' || true
grep -rn 'import com\.day\.cq\.mailer\.commons'                    "$project_root" --include='*.java' || true
grep -rn 'import com\.adobe\.granite\.httpcache\.api'              "$project_root" --include='*.java' || true
grep -rn 'import org\.apache\.jackrabbit\.webdav\.client\.methods' "$project_root" --include='*.java' || true
grep -rn 'import org\.apache\.commons\.fileupload\.'               "$project_root" --include='*.java' || true
grep -rn 'import com\.adobe\.cq\.smartcontent'                     "$project_root" --include='*.java' || true
grep -rn 'import opennlp\.tools\.'                                 "$project_root" --include='*.java' || true
grep -rn 'import com\.day\.cq\.commons\.predicate\.'               "$project_root" --include='*.java' || true
```

Only scan if today >= 2027-12-31:
```bash
grep -rEn 'import org\.apache\.commons\.lang\.[^3]'         "$project_root" --include='*.java' || true
grep -rEn 'import org\.apache\.commons\.collections\.[^4]'  "$project_root" --include='*.java' || true
grep -rn  'import org\.json\.'                              "$project_root" --include='*.java' || true
grep -rn  'import org\.apache\.sling\.runmode\.'            "$project_root" --include='*.java' || true
grep -rn  'import org\.apache\.sling\.commons\.json\.'      "$project_root" --include='*.java' || true
```

### 1c. Scan OSGi configs

OSGi configs are always scanned (all unmodifiable PIDs are already enforced):
```bash
grep -rn 'org\.apache\.sling\.commons\.log\.LogManager'                      "$project_root" --include='*.cfg' --include='*.cfg.json' --include='*.config' --include='*.xml' || true
grep -rn 'org\.apache\.sling\.jcr\.davex\.impl\.servlets\.SlingDavExServlet' "$project_root" --include='*.cfg' --include='*.cfg.json' --include='*.config' --include='*.xml' || true
grep -rn 'com\.adobe\.granite\.toggle\.impl\.dev\.DynamicToggleProviderImpl' "$project_root" --include='*.cfg' --include='*.cfg.json' --include='*.config' --include='*.xml' || true
grep -rn 'org\.apache\.http\.proxyconfigurator'                              "$project_root" --include='*.cfg' --include='*.cfg.json' --include='*.config' --include='*.xml' || true
grep -rn 'com\.day\.cq\.auth\.impl\.cug\.CugSupportImpl'                     "$project_root" --include='*.cfg' --include='*.cfg.json' --include='*.config' --include='*.xml' || true
grep -rn 'com\.day\.cq\.jcrclustersupport\.ClusterStartLevelController'      "$project_root" --include='*.cfg' --include='*.cfg.json' --include='*.config' --include='*.xml' || true
```

### 1d. Scan Maven dependencies

Always scan (already enforced):
```bash
grep -rn 'logback'           "$project_root" --include='pom.xml' || true
grep -rn 'log4j'             "$project_root" --include='pom.xml' || true
grep -rn 'guava'             "$project_root" --include='pom.xml' || true
grep -rn 'mongo-java-driver' "$project_root" --include='pom.xml' || true
grep -rn 'abdera'            "$project_root" --include='pom.xml' || true
```

Only scan if today >= 2027-03-31:
```bash
grep -rn 'jknack'  "$project_root" --include='pom.xml' || true
grep -rn 'opennlp' "$project_root" --include='pom.xml' || true
```

Only scan if today >= 2027-12-31:
```bash
grep -rn '<artifactId>commons-lang</artifactId>'        "$project_root" --include='pom.xml' || true
grep -rn '<artifactId>commons-collections</artifactId>' "$project_root" --include='pom.xml' || true
grep -rn '<artifactId>json</artifactId>'                "$project_root" --include='pom.xml' || true
```

### 1e. Record findings

For each hit, record: file path, line number, deprecated symbol, enforcement date, replacement.

**Severity mapping** (based on enforcement date relative to today):
- Already-enforced APIs → **CRITICAL** — deployments currently blocked
- Deadline passed (deadline_iso <= today) → **HIGH** — fix now to avoid upcoming enforcement
- Deadline in future (deadline_iso > today) → **OUT OF SCOPE** — do not scan or fix

Print a summary table:
```
Pre-flight scan results (today: YYYY-MM-DD):
  CRITICAL (already enforced):    N findings
  HIGH (deadline passed):         N findings
  Out of scope (future deadline): N APIs skipped
  Total in-scope findings:        N
```

**If zero in-scope findings**: STOP. Report: "No deprecated API usage detected for enforcement dates up to today. Project is compliant for the current enforcement window."

---

## Step 2: Initial Build (Baseline)

Build the project to verify it compiles before any migration changes.

```bash
$MVN_CMD clean install \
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
  > /tmp/mvn-aem-codeveloper.log 2>&1; \
MVN_EXIT=$?; \
echo "=== Maven exit code: $MVN_EXIT ==="; \
tail -150 /tmp/mvn-aem-codeveloper.log; \
exit $MVN_EXIT
```

**If exit code = 0**: Proceed to Step 3.

**If exit code != 0**: Read the build error output and fix if possible:

- **Dependency resolution failures** (401/403, missing artifacts):
  - If it's a customer-specific/private dependency → STOP. Report: "Missing customer-specific dependencies. Fix manually before running aem-codeveloper-plugin."
  - If it's a public library auth failure → STOP. Report: "Maven auth failure — fix settings.xml manually."
- **Infrastructure issues** (connection refused, network errors) → STOP
- **Compilation errors**: Fix and re-run. Retry up to 3 times total.

**If still failing after 3 attempts**: STOP. Report: "Project does not compile before migration. Fix the baseline build first."

---

## Step 3: Apply Automated Transformations

Run the Python transformation scripts. These handle mechanical changes that are safe to apply programmatically.

### 3a. Migrate deprecated Java imports

```bash
python3 ${AGENT_SKILL_DIR}/scripts/migrate_deprecated_imports.py \
  --project-path . \
  --config ${AGENT_SKILL_DIR}/configs/deprecated-imports.json
```

### 3b. Migrate deprecated Maven dependencies

```bash
python3 ${AGENT_SKILL_DIR}/scripts/migrate_deprecated_dependencies.py \
  --project-path . \
  --config ${AGENT_SKILL_DIR}/configs/deprecated-dependencies.json
```

### 3c. Remove unmodifiable OSGi configs

```bash
python3 ${AGENT_SKILL_DIR}/scripts/remove_unmodifiable_osgi_configs.py \
  --project-path . \
  --config ${AGENT_SKILL_DIR}/configs/unmodifiable-osgi-configs.json
```

**If any script fails**: Read the error output. If it's a parsing issue with a specific file,
fix the file and re-run the script. If it's a fundamental issue (e.g., no matching items found),
that's expected for projects that don't use those features — proceed to Step 4.

### 3d. Review what changed

```bash
git diff --stat
```

Print the list of modified files. This shows what the scripts touched. The agent should read
the diff to verify sensibility before proceeding.

---

## Step 4: Post-Transformation Build

Build the project to verify the automated transformations didn't break anything.

```bash
$MVN_CMD clean install \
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
  > /tmp/mvn-aem-codeveloper.log 2>&1; \
MVN_EXIT=$?; \
echo "=== Maven exit code: $MVN_EXIT ==="; \
tail -150 /tmp/mvn-aem-codeveloper.log; \
exit $MVN_EXIT
```

**If exit code = 0**: Proceed to Step 5 (skip straight to Step 6 if no further manual items remain).

**If exit code != 0**: Proceed to Step 5 — the AI-assisted fix phase will handle compilation errors.

---

## Step 5: AI-Assisted Code Fixes

Fix compilation errors that the automated scripts could not handle. Read `/tmp/mvn-aem-codeveloper.log`
to find specific errors.

Read [build-fix-constraints.md](../reference/build-fix-constraints.md) for the rules.

### Build Fix Iteration Pattern

1. Read the build log to identify the first failing module
2. Read the specific file(s) with errors using the `Read` tool
3. Understand the deprecated API that was partially migrated
4. Apply the minimal fix using the `Edit` tool
5. Add `// Fixed by AEM Codeveloper AI` above every code change
6. Re-run the build
7. Repeat up to 5 times total

### Common Fix Patterns

Only apply fix patterns for APIs that were in the **active enforcement scope** for this run
(i.e., those whose `deadline_iso <= today`, or already-enforced). Ignore patterns for
future-deadline APIs — they were not changed by the scripts and will not appear in build errors.

**Import renamed but API usage differs** _(always active — already enforced)_:
When a deprecated import was rewritten (e.g., `com.day.cq.xss.XSSFilter` → `org.apache.sling.xss.XSSFilter`)
but the replacement class has a different method signature:
1. Read the new class's API (check the import, look for the method in the AEM SDK)
2. Update the method call to match the new API
3. Mark: `// Fixed by AEM Codeveloper AI — method signature changed in org.apache.sling.xss`

**Dependency removed but code still references it** _(always active — already enforced)_:
When a pom.xml dependency was removed (e.g., logback) but code still imports it:
1. Remove the import and all usages of the removed class
2. Replace with the recommended alternative (see deprecation-reference.md)
3. Mark: `// Fixed by AEM Codeveloper AI — logback removed, using SLF4J`

**log4j → SLF4J migration** _(always active — already enforced)_:
```java
// Before:
import org.apache.log4j.Logger;
private static final Logger log = Logger.getLogger(MyClass.class);

// After:
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
// Fixed by AEM Codeveloper AI — log4j removed, migrated to SLF4J
private static final Logger log = LoggerFactory.getLogger(MyClass.class);
```

**Granite XSS → Sling XSS migration** _(active only if today >= 2027-03-31)_:
```java
// Before:
import com.adobe.granite.xss.XSSAPI;
@Reference private XSSAPI xssAPI;

// After:
import org.apache.sling.xss.XSSAPI;
// Fixed by AEM Codeveloper AI — com.adobe.granite.xss deprecated, using org.apache.sling.xss
@Reference private XSSAPI xssAPI;
```

**commons-lang v2 → v3 API differences** _(active only if today >= 2027-03-31)_:
`org.apache.commons.lang.StringUtils` methods are mostly compatible with `org.apache.commons.lang3.StringUtils`,
but some method signatures changed:
- `StringUtils.defaultString(Object)` → `StringUtils.defaultString(String)` (v3 doesn't accept Object)
- `StringUtils.chomp(String, String)` → `StringUtils.removeEnd(String, String)`
- `StringEscapeUtils` moved: `org.apache.commons.lang.StringEscapeUtils` → `org.apache.commons.text.StringEscapeUtils`

**commons-collections v3 → v4 API differences** _(active only if today >= 2027-12-31)_:
- Package root changed: `org.apache.commons.collections.` → `org.apache.commons.collections4.`
- `CollectionUtils.select(Collection, Predicate)` return type changed
- `Transformer` interface moved to `org.apache.commons.collections4.Transformer`
- Some deprecated utility methods removed entirely

### Manual-Only Items

Some findings CANNOT be auto-fixed. The agent must describe them in the report but NOT attempt code changes:

- **Felix webconsole references**: May require rethinking debug/admin approach entirely
- **Guava deeply integrated usage**: If Guava is used for caching, event bus, or immutable collections beyond simple `Lists.newArrayList()`, the replacement requires design decisions

If any of these are found, note them in the findings but do NOT attempt a fix. Report them as "manual action required" in Step 7.

---

## Step 6: Final Build Verification

Build the project one last time to verify everything compiles after all migrations and fixes.
This step always runs a `clean install` to ensure a definitive result.

```bash
$MVN_CMD clean install \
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
  > /tmp/mvn-aem-codeveloper.log 2>&1; \
MVN_EXIT=$?; \
echo "=== Maven exit code: $MVN_EXIT ==="; \
tail -150 /tmp/mvn-aem-codeveloper.log; \
exit $MVN_EXIT
```

**If exit code = 0**: Proceed to Step 7.

**If exit code != 0**: Attempt fixes (same constraints as Step 5). Retry up to 3 times total.

**If still failing after 3 attempts**: Report: "Final build failed. Migration is incomplete."
Still proceed to Step 6b to capture partial progress.

---

## Step 6b: Build Analyzer Validation

Run the AEM as a Cloud Service SDK Build Analyzer Maven Plugin to catch OSGi wiring issues,
content package structure problems, and deprecated API usage that a plain `mvn compile` misses.
This validates the project against Cloud Manager's actual deployment checks.

### 6b-i. Check if the plugin is already configured

```bash
grep -r "aemanalyser-maven-plugin" pom.xml **/pom.xml 2>/dev/null | head -5
```

**If found**: The plugin is already wired into the build. Run `mvn verify` without the skips
that suppress it:

```bash
$MVN_CMD verify \
  -DskipTests \
  -DskipFrontend=true \
  -Dassembly.skipAssembly=true \
  -Dcheckstyle.skip=true \
  -Dsling.install.skip=true \
  -Dexec.skip=true \
  -Djacoco.skip=true \
  > /tmp/mvn-analyzer.log 2>&1; \
MVN_EXIT=$?; \
echo "=== Build Analyzer exit code: $MVN_EXIT ==="; \
tail -150 /tmp/mvn-analyzer.log; \
exit $MVN_EXIT
```

Proceed to 6b-ii.

**If not found**: Temporarily inject the plugin into the root `pom.xml`, run the analysis,
then remove the injection. Follow these sub-steps exactly:

**6b-i-A. Inject the plugin** using the Edit tool — add this block inside the root pom.xml's
`<build><plugins>` section (create `<build><plugins>` if absent). Insert before `</plugins>`:

```xml
        <!-- AEM Codeveloper: temporary analyser — removed after Step 6b -->
        <plugin>
          <groupId>com.adobe.aem</groupId>
          <artifactId>aemanalyser-maven-plugin</artifactId>
          <version>1.6.12</version>
          <executions>
            <execution>
              <id>aem-analyser</id>
              <goals><goal>analyse</goal></goals>
            </execution>
          </executions>
        </plugin>
```

**6b-i-B. Run the analyser**:

```bash
$MVN_CMD verify \
  -DskipTests \
  -DskipFrontend=true \
  -Dassembly.skipAssembly=true \
  -Dcheckstyle.skip=true \
  -Dsling.install.skip=true \
  -Dexec.skip=true \
  -Djacoco.skip=true \
  > /tmp/mvn-analyzer.log 2>&1; \
MVN_EXIT=$?; \
echo "=== Build Analyzer exit code: $MVN_EXIT ==="; \
tail -150 /tmp/mvn-analyzer.log; \
exit $MVN_EXIT
```

**6b-i-C. Remove the injection** — regardless of whether the run passed or failed, use the
Edit tool to delete the entire plugin block added in step 6b-i-A (from the comment line through
`</plugin>`). Verify removal:

```bash
grep -c "aemanalyser-maven-plugin" pom.xml
```

Expected output: `0`. If non-zero, the removal failed — read pom.xml and remove manually.

> **Important**: The pom.xml must be restored to its original state before Step 7. The
> temporary injection must never appear in the final `git diff`.

### 6b-ii. Interpret analyzer output

The analyzer reports failures prefixed with `[ERROR]` or `Analyser task failed`. Common findings:

| Analyzer finding | What it means | Action |
|---|---|---|
| `Import-Package` not satisfied | Bundle imports a package no other bundle exports | Check if deprecated API was removed without a replacement |
| `api-regions-check` violation | Bundle uses an internal/private AEM API | Replace with public AEM API equivalent |
| `content-package-validation` failure | Malformed XML or invalid node type in content package | Fix the flagged content file |
| `bundle-unversioned-packages` | Missing version range on import | Add version constraint in `bnd.bnd` or `Import-Package` |
| Deprecated feature flagged | Deprecated config or API detected at bundle level | Already handled in Step 1–5; note if new finding |

**If exit code = 0**: Proceed to Step 7. Record: "Build Analyzer: PASSED".

**If exit code != 0**:
- Read `/tmp/mvn-analyzer.log` to identify specific failures
- Fix compilation-level issues using the same constraints as Step 5
- Re-run the analyzer once after fixes
- If still failing, record all remaining analyzer errors in the report under "Warnings" and proceed to Step 7

---

## Step 7: Generate Report

This is MANDATORY. Always produce a structured report.

### 7a. Review the changes

```bash
git diff --stat
```

Review to confirm:
- Java source files have import/API upgrades
- `pom.xml` files have dependency changes
- OSGi config files were removed where appropriate
- No unexpected files were modified

### 7b. Print the coding plugin report

```markdown
## AEM Codeveloper Report

**Scan root:** <path>
**Date:** <today>
**Final build status:** <SUCCESS | FAILED>

### Summary
> Enforcement scope: APIs with deadline <= <today>. Future-deadline APIs were not scanned or modified.

| Severity | Found | Auto-fixed (scripts) | AI-fixed | Manual required |
|---|---|---|---|---|
| CRITICAL (already enforced) | N | N | N | N |
| HIGH (deadline passed as of today) | N | N | N | N |

### Steps Completed
- [x] Step 1: Pre-flight scan — N findings
- [x] Step 2: Initial build — PASSED
- [x] Step 3: Automated transformations — N files modified
- [x] Step 4: Post-transformation build — PASSED/FAILED
- [x] Step 5: AI-assisted fixes — N fixes applied
- [x] Step 6: Final build — PASSED/FAILED
- [x] Step 6b: Build Analyzer — PASSED/FAILED/SKIPPED (not configured)
- [x] Step 7: Report generated

### Files Modified
<list from git diff --stat>

### Automated Fixes Applied
| File | Line | Change | Attribution |
|---|---|---|---|
| core/src/Foo.java | 5 | `org.apache.commons.lang.` → `org.apache.commons.lang3.` | Script |
| core/src/Bar.java | 12 | `Logger.getLogger()` → `LoggerFactory.getLogger()` | AI |

### Manual Action Required

Only list items for APIs that were **in scope** for this run (enforcement deadline <= today).
If a finding requires design decisions and cannot be auto-fixed, list it here.

#### Felix Webconsole References
- Files: <list of .java files importing org.apache.felix.webconsole.*>
- Action: Remove usage; webconsole is unavailable in Cloud Service

#### Guava (deeply integrated)
- Files: <list of .java files using Guava for caching, event bus, or complex data structures>
- Action: Replace with JDK collections or Apache Commons Collections 4 — requires design decisions

### Future Enforcement (not fixed this run)

These APIs have deadlines in the future as of today (<today>). Re-run the skill after each
deadline passes to pick them up automatically.

| API | Deadline | Status |
|---|---|---|
| `com.adobe.granite.xss`, `com.day.cq.xss`, `handlebars`, `tika`, `bson`, `fileupload`, `smartcontent`, `opennlp`, `oak.blob`, `contentsync`, `mailer`, `httpcache`, `webdav`, `cq.commons.predicate` | 2027-03-31 | <active if today >= 2027-03-31, else future> |
| `commons.lang` v2, `commons.collections` v3, `org.json`, `sling.runmode`, `sling.commons.json`, `osgi.service.http` | 2027-12-31 | <active if today >= 2027-12-31, else future> |

### Errors
<list of errors encountered, or "None">

### Warnings
<list of warnings, or "None">

### Next Steps
1. Trigger a Cloud Manager code quality pipeline to confirm compliance
2. Re-run this skill after future deadlines pass to pick up remaining APIs automatically
3. Run tests: `mvn test` to verify no behavioral regressions
```

---

## Summary

When the workflow completes, the working directory contains:

1. **Script changes**: Import rewrites, dependency updates, OSGi config removal
2. **AI fixes**: Compilation errors that scripts could not handle (marked with `// Fixed by AEM Codeveloper AI`)
3. **Unchanged manual items**: Documented in the report for human follow-up
4. **Build verification**: Final build status confirms whether the project compiles
5. **Build Analyzer validation**: OSGi wiring, content package structure, and API region checks — mirrors Cloud Manager's actual deployment gates
