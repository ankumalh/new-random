# Build Fix Constraints

Rules the agent MUST follow when fixing build errors during deprecated API migration.

## What You CAN Fix

- Compilation errors caused by import rewrites (renamed class has different method signature)
- Missing imports due to package relocations (e.g., commons-lang v2 → v3)
- Deprecated API usage that no longer compiles after dependency version bump
- Missing dependencies that need to be added to `pom.xml` as a result of migration
- Type mismatches from API changes (e.g., `StringUtils.defaultString(Object)` → `String`)

## What You CANNOT Modify

- README files, documentation
- `.gitignore`, `Dockerfile`, `docker-compose.yml`
- Configuration files (`settings.xml`, `toolchains.xml`)
- Build/deploy scripts
- Test data files
- Business logic in working code (only fix compilation errors, don't refactor)
- AEM component dialog structures (`.content.xml`)
- Content packages (`ui.content/`)
- Dispatcher configurations

## javax vs jakarta — NEVER Migrate

AEM as a Cloud Service uses the **javax** namespace for Servlet API, JCR, etc.
The AEM SDK ships `javax.*` APIs.

**NEVER replace `javax.*` imports with `jakarta.*`** — this will break the build.

If you see `javax` import errors, fix them by ensuring the correct AEM SDK dependency
is present, NOT by changing the import namespace.

## Change Attribution

Add this comment above EVERY code change you make:

```java
// Fixed by AEM Codeveloper AI
```

For XML/POM changes:

```xml
<!-- Fixed by AEM Codeveloper AI -->
```

This distinguishes AI fixes from script-applied changes in the final diff.

## Build Fix Iteration Pattern

1. Run the build command
2. If exit code = 0 → SUCCESS, move on
3. If exit code != 0 → read the error output from `/tmp/mvn-aem-codeveloper.log`
4. Identify the first failing module (fix root cause first)
5. Read the failing source file with the `Read` tool
6. Apply minimal fix with the `Edit` tool — do NOT rewrite surrounding code
7. Re-run the build
8. Repeat up to the retry limit (3 for final build, 5 for post-transformation)
9. If still failing → report failure and proceed to the report step

## Dependency Resolution Failures

When a build fails due to missing dependencies AFTER migration:

- **Script bumped a version that doesn't exist**: Revert to the previous version and note it in the report
- **Removed dependency still needed**: Re-add it with the correct replacement coordinates
- **Customer-specific/private dependency**: STOP. Report as requiring manual intervention.
- **Network/auth failure**: STOP. Report as infrastructure issue.

## Import Migration Side Effects

When `migrate_deprecated_imports.py` rewrites an import, the class API may differ between
the old and new packages. Common cases:

| Migration | API Difference | Fix Pattern |
|---|---|---|
| `commons-lang` → `commons-lang3` | `StringUtils.defaultString(Object)` removed | Cast to `String` or use `Objects.toString()` |
| `commons-lang` → `commons-lang3` | `StringEscapeUtils` moved to `commons-text` | Add `commons-text` dependency + update import |
| `commons-collections` → `collections4` | Return types changed on some methods | Add explicit casts or use new method names |
| `com.day.cq.xss` → `org.apache.sling.xss` | `XSSFilter` → `XSSAPI` (different class) | Rewrite usage to use `XSSAPI` methods |
| `log4j` → `slf4j` | `Logger.getLogger()` → `LoggerFactory.getLogger()` | Handled by script, but check for `log4j.Level`, `log4j.Appender` etc. |
| `Granite XSS` → `Sling XSS` | Method names mostly identical | Usually compiles without further changes |

## Scope Limits

Do NOT attempt to fix:

- **JavaScript Use API** files — these need new Java classes written from scratch
- **SPA Editor** code — architectural migration, not a compilation fix
- **Workflow definitions** — DAM Asset Update workflows are AEM config, not Java
- **OSGi bundle configuration** — `org.apache.felix.webconsole` usage may need rethinking
- **Deeply integrated Guava** — if Guava is used for caching (LoadingCache), event bus, or
  custom collections, the replacement requires design decisions beyond import renaming
