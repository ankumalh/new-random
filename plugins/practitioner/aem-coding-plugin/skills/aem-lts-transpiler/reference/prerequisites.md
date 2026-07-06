# Prerequisites

## Required Tools

### Java Development Kits

The migration requires multiple JDK versions installed simultaneously. The
sandbox base image is expected to ship JDK 8, 11, and 21 under `/usr/lib/jvm/`.

**Do NOT hardcode JDK paths.** Discover them at runtime:

```bash
ls /usr/lib/jvm/ 2>/dev/null
```

Look for directories containing `8`, `11`, and `21` in their names:

| JDK | Purpose |
|-----|---------|
| JDK 8 | Build projects originally on Java 8 |
| JDK 11 | Run OpenRewrite Java migration recipes, build Java 11 projects |
| JDK 21 | Build migrated project, run Mockito migration |

Verify by discovering and testing:

```bash
# Discover
JAVA8_HOME=$(ls -d /usr/lib/jvm/*8* 2>/dev/null | head -1)
JAVA11_HOME=$(ls -d /usr/lib/jvm/*11* 2>/dev/null | head -1)
JAVA21_HOME=$(ls -d /usr/lib/jvm/*21* 2>/dev/null | head -1)

# Verify
"$JAVA8_HOME/bin/java" -version    # Should show 1.8.x
"$JAVA11_HOME/bin/java" -version   # Should show 11.x
"$JAVA21_HOME/bin/java" -version   # Should show 21.x
```

**CRITICAL**: If any required JDK (8, 11, 21) is not found, STOP and report the
missing JDK to the orchestrator.

### Apache Maven

- Version: 3.9.x recommended
- Verify: `mvn --version`
- Local repository defaults to `~/.m2/repository`

### Python 3

- Version: 3.10+ required (for the POM manipulation scripts)

### Git

- Required for the final `git diff --stat` at Step 9
- Verify: `git --version`

## Environment Variables

| Variable | Description |
|----------|-------------|
| `project_root` | Absolute path passed by the orchestrator. Contains `pom.xml`. Used as working directory for all Maven commands and as `--project-path` for all scripts. |
| `AGENT_SKILL_DIR` | Path to this skill's directory. Use `${AGENT_SKILL_DIR}/scripts/`, `${AGENT_SKILL_DIR}/recipes/`, and `${AGENT_SKILL_DIR}/configs/` to locate bundled resources. Do not hardcode absolute paths. |

## Pre-flight Checks

Before starting migration, verify:

1. `$project_root/pom.xml` exists
2. `$project_root/.git` exists (needed for the final `git diff --stat`)
3. All required JDKs are accessible (`ls /usr/lib/jvm/`)
4. Maven can resolve dependencies (network access to Maven Central or internal repos)

If any check fails, STOP and return an early Step 9 report to the orchestrator
with the missing prerequisite documented under **Errors**.
