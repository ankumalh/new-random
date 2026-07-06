# OpenRewrite Commands

Exact Maven commands used for Java and Mockito migrations.

**CRITICAL — Output size**: All Maven commands MUST redirect output to
`/tmp/mvn-lts.log` and use `tail` to return only the last 150 lines. This
prevents exceeding the 1 MB tool output buffer limit. The full log remains
available at `/tmp/mvn-lts.log` for inspection.

## Java Migration (8/11 → 21)

Runs the `java_upgrade.yml` recipe using OpenRewrite with JDK 11.

**IMPORTANT**: Replace `<JAVA11_HOME_PATH>` with the actual JDK 11 directory
discovered via `ls /usr/lib/jvm/` (e.g., `/usr/lib/jvm/jdk-11.0.22`). Always
use `export` + `&&` chaining — do NOT use the `env VAR=value` prefix pattern.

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

**Why JDK 11?** OpenRewrite needs to parse the source code. JDK 11 can parse
both Java 8 and 11 source. JDK 21 is NOT used here because it may fail to
compile pre-migration code.

**Fallback to JDK 8**: If OpenRewrite fails with JDK 11 and the source project
is Java 8, retry with the JDK 8 path. Some Java 8 projects have toolchain or
dependency configurations that only work with JDK 8.

### What `java_upgrade.yml` Does

- Migrates Java 8 → 11 → 17 → 21 in sequence (excludes `javax` → `jakarta`)
- Removes unused imports and illegal semicolons
- Updates deprecated APIs (`Thread.stop`, `URL` constructors, `Subject` methods, `finalize`)
- Adds `SequencedCollection` usage
- Upgrades build plugins: `bnd-maven-plugin` → 6.4.0, `maven-bundle-plugin` → 6.0.0, `maven-scr-plugin` → 1.26.4
- Upgrades `uber-jar` to 6.6.0 with the `apis` classifier
- Migrates `aem-groovy-console*` groupId to `be.orbinson.aem`
- Upgrades `jacoco-maven-plugin` to 0.8.12 (required for JDK 21 compatibility)
- Sets `maven-compiler-plugin` release to 21
- Updates toolchain JDK version to 21
- Adds Guava 33.4.5-jre and Jetty 12.0.22 if used

## Mockito Migration (1 → 5)

Runs the `mockito_upgrade.yml` recipe using OpenRewrite with JDK 21.

**IMPORTANT**: Replace `<JAVA21_HOME_PATH>` with the actual JDK 21 directory
discovered via `ls /usr/lib/jvm/`. Always use `export` + `&&` chaining.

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

**Why JDK 21?** By this point, the project has been migrated to Java 21.
Mockito migration runs with the target JDK since the codebase is already on
Java 21.

### What `mockito_upgrade.yml` Does

- Full 1 → 3 → 4 → 5 migration chain:
  - 1 → 3: Migrates deprecated APIs (`anyVararg`, `anyObject`, `anyListOf`, `anySetOf`, `anyMapOf`, `anyCollectionOf`, `anyIterableOf`, `verifyZeroInteractions`, `getArgumentAt`, etc.)
  - 1 → 3: Replaces PowerMockito with Mockito native static mocking (`ReplacePowerMockito`)
  - 1 → 3: Migrates JUnit 4 runner to JUnit 5 extension (`MockitoJUnitToMockitoExtension`)
  - 3 → 4: Converts `when()` on static to `mockStatic()` pattern
  - 4 → 5: Removes `mockito-inline` (merged into `mockito-core` in 5.x)
- Replaces `org.mockito.Matchers` → `org.mockito.ArgumentMatchers`
- Upgrades `mockito-core` to 5.x, `byte-buddy` to 1.15.x
- Removes `FieldSetter.setField()` usage (internal API removed in 5.x)
- Cleans up unused Mockito imports

## Maven Build Command Reference

Used for all build verification phases (initial, pre-Mockito, final).

### Incremental with fallback (Steps 2 and 6)

Steps 2 and 6 first attempt `mvn install` (no `clean`) to leverage the
pre-populated Maven cache. If the incremental build fails (e.g., corrupt
cached artifact or stale state), it automatically falls back to
`mvn clean install`.

```bash
cd "$project_root" && \
export JAVA_HOME=<JDK_PATH> && \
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

### Clean install only (Step 8)

Step 8 is the final verification and always runs `mvn clean install` to ensure
a definitive result.

```bash
cd "$project_root" && \
export JAVA_HOME=<JDK_PATH> && \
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

### Build Phases and JDK Used

| Phase | JDK | Build strategy | Purpose |
|-------|-----|----------------|---------|
| Initial build (Step 2) | Source (8 or 11) | `install` then fallback `clean install` | Populate reactor artifacts, leverage cache |
| Pre-Mockito build (Step 6) | 21 | `install` then fallback `clean install` | Verify Java 21 migration succeeded |
| Final build (Step 8) | 21 | `clean install` (always) | Definitive verification after all migrations |
