# Prerequisites

## Required Tools

### Java Development Kit

The project's existing JDK must be available. AEM as a Cloud Service projects typically use
JDK 11 or JDK 21.

Verify:

```bash
java -version
```

If the project specifies a different JDK via `.cloudmanager/java-version` or
`maven-compiler-plugin` configuration, ensure that JDK is available.

### Apache Maven

- Version: 3.9.x recommended
- Verify: `mvn --version`
- If the project ships a Maven wrapper (`./mvnw`), prefer using it

### Python 3

- Version: 3.10+ required (for the transformation scripts)
- Verify: `python3 --version`
- Required modules: `xml.etree.ElementTree`, `json`, `re`, `os` (all stdlib — no pip installs needed)

### Git

- Required for tracking changes and generating the final diff
- Verify: `git --version`

## Pre-flight Checks

Before starting migration, verify:

1. `pom.xml` exists in the current directory (project root)
2. The project has a `.git` directory (needed for change tracking)
3. Maven can resolve dependencies (network access to Maven Central or internal repos)
4. The project compiles successfully (Step 2 in the workflow will verify this)

## Environment Notes

- Reference bundled scripts and configs as `${AGENT_SKILL_DIR}/scripts/…` and `${AGENT_SKILL_DIR}/configs/…`
- Maven output is redirected to `/tmp/mvn-aem-codeveloper.log` to avoid exceeding output buffer limits
- All Python scripts are standalone and use only stdlib modules
