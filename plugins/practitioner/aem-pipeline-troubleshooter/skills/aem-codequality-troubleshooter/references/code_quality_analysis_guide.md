# Code Quality Analysis Guide

## Overview

AEM Cloud Manager Code Quality steps use SonarQube to scan Java code for bugs, vulnerabilities, code smells, and security hotspots. A failed or cancelled codeQuality step generates a `project_issues.csv` report containing all detected issues.

## Step Status Types

### CANCELLED Status
- **Meaning**: Quality gate breach — SonarQube scan completed but found blocking issues
- **Typical cause**: BLOCKER or CRITICAL severity issues exceed the quality gate threshold
- **Action**: Fix the reported issues and re-run the pipeline

### FAILED Status
- **Meaning**: Scan execution failure — SonarQube could not complete the analysis
- **Typical causes**:
  - Invalid SonarQube configuration (`sonar-project.properties`)
  - Parsing errors in source files
  - Out-of-memory during analysis
  - SonarQube server connectivity issues
- **Action**: Check `code_quality_scan.log` for error details

## CSV Format

```csv
Creation Date,File Location,Line Number,Issue,Type,Severity,Effort,Rule,Tags,Documentation,Project File Location
2024-07-08T10:30:00+0000,com/example/MyClass.java,42,"Close this resource",Bug,BLOCKER,5min,java:S2095,"error-handling,leak",https://rules.sonarsource.com/java/RSPEC-2095,core/src/main/java/com/example/MyClass.java
```

### Fields

| Field | Description |
|-------|-------------|
| Creation Date | ISO 8601 timestamp when the issue was first detected |
| File Location | Package-relative file path (e.g., `com/example/MyClass.java`) |
| Line Number | Line number where the issue occurs |
| Issue | Short description of the issue |
| Type | Bug \| Code Smell \| Vulnerability \| Security Hotspot |
| Severity | BLOCKER \| CRITICAL \| MAJOR \| MINOR \| INFO |
| Effort | Estimated time to fix (e.g., "5min", "1h") |
| Rule | SonarQube rule ID (e.g., `java:S2095`) |
| Tags | Comma-separated tags (e.g., "error-handling,leak") |
| Documentation | URL to rule documentation |
| Project File Location | Absolute project path (e.g., `core/src/main/java/com/example/MyClass.java`) |

## Priority Rules

When analyzing a large CSV report, always prioritize issues in this order:

### 1. BLOCKER Severity (Highest Priority)
- **Impact**: Blocks deployment — must be fixed immediately
- **Common examples**:
  - Resource leaks (unclosed streams, database connections)
  - Null pointer dereferences in critical paths
  - Security vulnerabilities with immediate exploitability

**Selection rule**: Include ALL BLOCKER issues, even if it exceeds `max_issues`.

### 2. CRITICAL Severity
- **Impact**: High likelihood of runtime failure or security breach
- **Common examples**:
  - Unhandled exceptions in critical code paths
  - SQL injection vulnerabilities
  - Thread safety violations

### 3. MAJOR Severity Bugs (Not Code Smells)
- **Impact**: Production bugs waiting to happen
- **Selection rule**: Prioritize `Type == Bug` over `Type == Code Smell` within MAJOR severity

### 4. MAJOR Severity (Other Types)
- **Impact**: Code quality issues that may lead to maintenance problems

### 5. MINOR and INFO Severity
- **Impact**: Low — typically cosmetic or style issues
- **Selection rule**: Only include if no higher-severity issues exist

## Parsing Strategy

### Step 1: Count Issues by Severity

Read the CSV header to confirm format, then count rows by severity:

```python
severity_counts = {
    "BLOCKER": 0,
    "CRITICAL": 0,
    "MAJOR": 0,
    "MINOR": 0,
    "INFO": 0
}

# Parse CSV and increment counts
```

### Step 2: Extract High-Priority Issues

Create a priority queue:
1. All BLOCKER issues
2. All CRITICAL issues (if room remains in `max_issues`)
3. MAJOR Bugs (if room remains)
4. Other MAJOR issues (if room remains)
5. MINOR/INFO (if room remains)

**Important**: Never skip BLOCKER issues for diversity. If there are 8 BLOCKER issues and `max_issues=5`, return all 8.

### Step 3: Deduplicate by Rule

If the same rule appears multiple times (e.g., `java:S2095` in 10 files), group them:
- Present the most critical instance first
- Summarize: "This rule violation appears in 10 files: {list of files}"

### Step 4: Enrich with Context

For each issue, provide:
- **Diagnosis**: Why this is a problem (1-2 sentences)
- **Remediation**: 3-5 actionable steps specific to the file and line number
- **AEM context**: If the issue relates to AEM patterns (OSGi services, Sling models, JCR queries, etc.)

## Common Issue Types

### Resource Leaks (java:S2095)
**Pattern**: Unclosed `InputStream`, `OutputStream`, `Reader`, `Writer`, `Connection`, `Statement`, `ResultSet`, `ExecutorService`

**Example**:
```java
InputStream stream = resource.adaptTo(InputStream.class); // Line 42
// stream never closed → memory leak
```

**Remediation**:
1. Wrap resource creation in try-with-resources block
2. Or add explicit `finally` block with `close()` call
3. Verify fix compiles and test resource cleanup

### Null Pointer Dereferences (java:S2259)
**Pattern**: Dereferencing a variable that may be null

**Example**:
```java
String value = properties.get("key"); // May return null
int length = value.length(); // NPE if value is null
```

**Remediation**:
1. Add null check before dereferencing
2. Or use `Optional` pattern
3. Verify all code paths handle null case

### Deprecated API Usage (java:S1874)
**Pattern**: Using AEM APIs marked `@Deprecated`

**Example**:
```java
@Reference
private ResourceResolverFactory resolverFactory;

ResourceResolver resolver = resolverFactory.getAdministrativeResourceResolver(null); // Deprecated
```

**Remediation**:
1. Replace with service user authentication
2. Update `sling-mapping.xml` to define service user
3. Test with proper service user permissions

### SQL Injection (java:S2077, java:S3649)
**Pattern**: User input concatenated into SQL/JCR queries without sanitization

**Example**:
```java
String query = "SELECT * FROM [nt:unstructured] WHERE name = '" + userInput + "'"; // SQL injection risk
```

**Remediation**:
1. Replace string concatenation with parameterized queries
2. Use JCR query builder API with bind variables
3. Sanitize user input with whitelist validation

## Quality Gate Breach Analysis

When step status is CANCELLED:

1. Check if BLOCKER or CRITICAL issues exceed the gate threshold
2. Identify the specific gate condition that failed (check execution metrics if available)
3. Focus remediation on BLOCKER issues first — fixing them may bring the gate back to passing

## Scan Failure Analysis

When step status is FAILED:

1. Read `code_quality_scan.log` for error messages
2. Common patterns:
   - `SonarQube server [http://...] can not be reached` → connectivity issue
   - `Error parsing source file` → syntax error in Java file
   - `java.lang.OutOfMemoryError` → increase `sonar.scanner.javaOpts` in configuration
   - `Property sonar.projectKey is missing` → invalid `sonar-project.properties`

## Large CSV Handling

If `project_issues.csv` exceeds 10,000 lines:

1. Use `read` with `offset` and `limit` to parse in chunks
2. Count severity distribution first (single pass)
3. Extract high-priority issues only (no need to read MINOR/INFO issues)

Example chunked parsing:
```
read("/workspace/.logs/project_issues.csv", offset=0, limit=1000)
read("/workspace/.logs/project_issues.csv", offset=1000, limit=1000)
...
```

## Output Format Expectations

The orchestrator expects JSON-like structured findings:

```json
{
  "step_status": "CANCELLED",
  "total_issues": 207,
  "blocker_count": 3,
  "critical_count": 12,
  "major_count": 89,
  "top_issues": [
    {
      "priority": 1,
      "rule": "java:S2095",
      "file": "core/src/main/java/com/example/MyServlet.java",
      "line": "184",
      "severity": "BLOCKER",
      "type": "Bug",
      "message": "Close this 'InputStream' in a finally clause.",
      "diagnosis": "Unclosed InputStream causes memory leak...",
      "remediation": [
        "Wrap InputStream creation in try-with-resources",
        "Or add finally block with explicit close()",
        "Test resource cleanup with JMeter stress test"
      ]
    }
  ]
}
```

## Edge Cases

### Empty CSV
- **Cause**: Scan started but no issues detected (unexpected if step is FAILED/CANCELLED)
- **Action**: Return findings with `total_issues: 0` and guidance to check scan logs

### CSV Missing Header
- **Cause**: Malformed CSV export
- **Action**: Attempt to parse as raw CSV (assume column order from standard format)

### All Issues Are MINOR/INFO
- **Cause**: Quality gate set too strict, or scan misconfigured
- **Action**: Still report top 5 issues, note that no BLOCKER/CRITICAL issues exist

### Duplicate Rules Across Many Files
- **Example**: `java:S1192` (string literal duplication) in 50 files
- **Action**: Group by rule, show top 3 instances, summarize "affects 50 files"

## References

- [SonarQube Java Rules](https://rules.sonarsource.com/java/)
- [AEM Code Quality Best Practices](https://experienceleague.adobe.com/docs/experience-manager-cloud-service/content/implementing/using-cloud-manager/test-results/overview-test-results.html#code-quality-testing)
- [Cloud Manager Quality Gates](https://experienceleague.adobe.com/docs/experience-manager-cloud-manager/content/using/code-quality-testing.html)
