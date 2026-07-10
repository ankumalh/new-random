# WEB-TIER PIPELINE BUILD PHASE TROUBLESHOOTING GUIDE

> Source: aem-agent-marketplace-webtier-pipeline-knowledge-base
> 
> This guide provides specific fixes for BUILD phase buildWebTier step failures in web-tier pipelines.
> Web-tier pipelines validate and deploy Apache/Dispatcher HTTPD configurations for AEM as a Cloud Service.

**SCOPE:** This guide covers ONLY the BUILD phase buildWebTier step. It does NOT cover:
- codeQuality step (code scanning/quality gates)
- deployWebTier step (deployment phase)

---

## Overview

The buildWebTier step in the BUILD phase validates Apache/Dispatcher configurations. Failures typically occur in one of three sub-phases:

1. **VALIDATE_STATIC** — Syntax and policy validation without running dispatcher
2. **VALIDATE_WITH_DISPATCHER** — Runtime validation with live Apache/Dispatcher
3. **CREATE_DISPATCHER_CONFIGURATION_ZIP (build-zip)** — Package creation and opt-in validation

---

## STEP 1: ERROR IDENTIFICATION & CLASSIFICATION

### Error Code Format

`BUILD_WEB_TIER_<PHASE>_<TYPE>`

### Error Codes by Type

- `BUILD_WEB_TIER_VALIDATE_STATIC_TEST_FAILURE`
- `BUILD_WEB_TIER_VALIDATE_STATIC_SCRIPT_ERROR`
- `BUILD_WEB_TIER_VALIDATE_WITH_DISPATCHER_TEST_FAILURE`
- `BUILD_WEB_TIER_VALIDATE_WITH_DISPATCHER_SCRIPT_ERROR`
- `BUILD_WEB_TIER_BUILD_ZIP_TEST_FAILURE`
- `BUILD_WEB_TIER_BUILD_ZIP_SCRIPT_ERROR`

### Error Classification

- **TEST_FAILURE** → Customer configuration issue (fixable by user)
- **SCRIPT_ERROR** → Service infrastructure issue (contact Adobe Support)

### Exit Codes

| Exit Code | Issue | Action |
|-----------|-------|--------|
| 441 | Missing opt-in file | Check Code Location and create opt-in file |
| 11 | Configuration validation failure | Fix syntax, log levels, forbidden directives, or immutable files |
| 39 | Timeout waiting for build artifacts | Contact Adobe Support |
| 0 | Success | - |

---

## STEP 2: VALIDATION PHASE UNDERSTANDING

### PHASE 1: VALIDATE_STATIC (most common failures)

Validates configuration WITHOUT running dispatcher:

✓ **Opt-in file**: `opt-in/USE_SOURCES_DIRECTLY` must exist  
✓ **Immutable files**: Base config files cannot be modified  
✓ **Dispatcher syntax**: .any files must have valid syntax  
✓ **Log levels**: Cannot use trace8/debug (must be warn/error)  
✓ **Forbidden directives**: Cannot use LoadModule, Listen, ServerRoot, etc.

### PHASE 2: VALIDATE_WITH_DISPATCHER (runtime failures)

Validates WITH live Apache/Dispatcher:

✓ Apache startup with configuration  
✓ Virtual host accessibility  
✓ HTTP endpoint responses  
✓ Rewrite rule execution  
✓ Cache behavior  
✓ Filter rule security

---

## STEP 3: COMMON ISSUES & FIXES

### ISSUE 1: Missing Opt-In File / Wrong Code Location (Exit Code 44 or 441)

#### Context

The build step cannot fail by itself. This failure indicates the pipeline was not configured properly. There can be multiple possible reasons — list ALL of them and recommend the user check each.

Pipeline config reference: Experience League — Cloud Manager CI/CD pipelines (Source Code / Code Location screenshots). Doc topic: Introduction to CI/CD pipelines in AEM as a Cloud Service.

#### Symptoms

- `"Opt-in file /dispatcher/opt-in/USE_SOURCES_DIRECTLY is not present. Build aborted."`
- Stage: CREATE_DISPATCHER_CONFIGURATION_ZIP (build-zip)
- errorCode: `BUILD_WEB_TIER_BUILD_ZIP_TEST_FAILURE` or `BUILD_WEB_TIER_VALIDATE_STATIC_TEST_FAILURE`
- exitCode: 44 or 441

#### ALL POSSIBLE ROOT CAUSES (check each)

⚠️ **ROOT CAUSE 1: Code Location (source code) not set or wrong (MOST COMMON)**

The web-tier pipeline has a "Source Code" configuration with Repository, Branch, and "Code Location". Code Location must be set to the directory that contains `opt-in/`, `conf.d/`, and `conf.dispatcher.d/`. If Code Location is wrong or empty, the pipeline cannot find your dispatcher config or opt-in file.

**How to fix** (see Experience League image for reference):
1. Go to Cloud Manager → Programs → Your Program → Pipelines
2. Click the "..." menu on your web-tier pipeline → Edit
3. Go to the "Source Code" tab
4. Verify Repository and Branch, then set "Code Location" correctly (e.g. `/dispatcher/src`) — as shown in the image

The Code Location must point to the directory that CONTAINS your dispatcher config (the parent of `conf.d/` and `conf.dispatcher.d/`).

**Expected repository structure and correct Code Location:**

```
my-project/                          ← Repository root
└── dispatcher/                      ← Code Location might be here...
    └── src/                         ← ...or here (depends on your structure)
        ├── opt-in/
        │   └── USE_SOURCES_DIRECTLY  ← Required opt-in file
        ├── conf.d/
        │   ├── available_vhosts/
        │   ├── enabled_vhosts/
        │   ├── rewrites/
        │   └── variables/
        └── conf.dispatcher.d/
            ├── available_farms/
            ├── enabled_farms/
            ├── cache/
            ├── clientheaders/
            ├── filters/
            ├── renders/
            └── virtualhosts/
```

**Common misconfiguration examples (ROOT CAUSE 1 / path mismatch):**
- Code Location is "/" but config is in "/dispatcher/src" → Fix: set to "/dispatcher/src"
- Code Location is "/dispatcher" but config is in "/dispatcher/src" → Fix: set to "/dispatcher/src"
- Code Location is "/dispatcher/src" but config is directly in "/dispatcher" → Fix: set to "/dispatcher"

Fix: Update the Code Location in Cloud Manager pipeline settings to match the actual path where `opt-in/`, `conf.d/`, and `conf.dispatcher.d/` exist. Also verify Repository and Branch point to the repo/branch that contains your config.

---

⚠️ **ROOT CAUSE 2: Opt-in file genuinely missing at path (Code Location correct)**

If the Code Location IS correct but the file doesn't exist:

```bash
cd dispatcher/src          # Navigate to your dispatcher config root
mkdir -p opt-in
touch opt-in/USE_SOURCES_DIRECTLY
git add opt-in/USE_SOURCES_DIRECTLY
git commit -m "Add web-tier pipeline opt-in file"
git push
```

**Why**: This file tells the build system to use your configuration directly in flexible mode (required for AEMaaCS web-tier pipelines).

---

⚠️ **ROOT CAUSE 3: Repository structure wrong at Code Location path**

At the path Code Location points to, flexible-mode structure is missing (no `opt-in/`, or no `conf.d/`, or no `conf.dispatcher.d/`). Add the missing folders and opt-in file, or move your config so it lives under the path Code Location points to.

---

⚠️ **ROOT CAUSE 4: Wrong repository or branch**

Pipeline Source Code tab is set to a different repository or branch that does not contain your dispatcher config or opt-in file. Set Repository and Branch to the repo/branch where `opt-in/`, `conf.d/`, and `conf.dispatcher.d/` exist.

---

#### Verification

After fixing, verify your directory at the Code Location path contains:
- ✓ `opt-in/USE_SOURCES_DIRECTLY`
- ✓ `conf.d/` (with `available_vhosts/`, `enabled_vhosts/`, `rewrites/`, `variables/`)
- ✓ `conf.dispatcher.d/` (with `available_farms/`, `enabled_farms/`, `cache/`, `filters/`)

---

### ISSUE 2: Excessive Log Level (Exit Code 11)

#### Symptoms

- `"Excessive log level 'trace8' found"`
- `"LogLevel debug"` or `"LogLevel trace*"`
- exitCode: 11

#### Fix

```apache
# Find and fix in .vhost files and global.vars

# Bad - causes validation failure
LogLevel trace8
LogLevel debug

# Good - passes validation
LogLevel warn
LogLevel error
```

#### Where to look

- `dispatcher/src/conf.d/variables/global.vars`
- `dispatcher/src/conf.d/available_vhosts/*.vhost`

---

### ISSUE 3: Forbidden Directives (Exit Code 11)

#### Symptoms

- `"LoadModule directive not allowed"`
- `"Listen directive not allowed"`
- `"Forbidden directive found"`

#### Platform-Managed Directives (FORBIDDEN)

❌ **LoadModule** → Modules pre-loaded by platform  
Remove: `LoadModule dispatcher_module modules/mod_dispatcher.so`  
Use: `<IfModule dispatcher_module> ... </IfModule>`

❌ **Listen** → Port binding is platform-managed  
Remove: `Listen 80`, `Listen 443`, `Listen 8080`

❌ **ServerRoot** → Root directory is platform-controlled  
Remove: `ServerRoot "/etc/httpd"`

❌ **User / Group** → Process ownership is platform-managed  
Remove: `User apache`, `Group apache`

❌ **PidFile** → Process management is platform-controlled  
Remove: `PidFile /var/run/httpd/httpd.pid`

---

### ISSUE 4: Dispatcher Syntax Errors (Exit Code 11)

#### Symptoms

- `"Syntax error in dispatcher.any line X"`
- `"Missing closing brace"`
- `"Invalid glob pattern"`

#### Common fixes

**Missing closing braces:**

```apache
# Bad
/cache {
  /rules {
    /0000 { /glob "*" /type "allow" }
  # Missing }

# Good
/cache {
  /rules {
    /0000 { /glob "*" /type "allow" }
  }
  /invalidate {
    /0000 { /glob "*" /type "deny" }
  }
}
```

**Invalid property syntax:**

```apache
# Bad - missing /hostname prefix
/renders {
  /rend01 {
    hostname "127.0.0.1"
  }
}

# Good
/renders {
  /rend01 {
    /hostname "127.0.0.1"
    /port "4503"
  }
}
```

---

### ISSUE 5: Immutable File Modifications (Exit Code 11)

#### Symptoms

- `"!! immutable file 'X' has been changed!"`
- `"diff output shows modified Include directive"`

#### Immutable Files (DO NOT MODIFY)

- `conf.d/dispatcher_vhost.conf`
- `conf.dispatcher.d/dispatcher.any`
- `conf.dispatcher.d/cache/default_invalidate.any`

#### Fix

```bash
# Revert the immutable file
cd dispatcher/src
git checkout origin/main -- conf.d/dispatcher_vhost.conf
git commit -m "Revert immutable file modifications"

# Apply customizations in ALLOWED locations:
# ✅ conf.d/enabled_vhosts/*.vhost
# ✅ conf.d/rewrites/*.rules
# ✅ conf.dispatcher.d/enabled_farms/*.farm
```

---

## STEP 4: LOCAL TESTING

Test locally with Dispatcher SDK before pushing to pipeline:

### Syntax Validation (VALIDATE_STATIC equivalent)

```bash
cd dispatcher
docker run -it -v $PWD/src:/tmp/src \
  adobe/aem-ethos-dispatcher-publish:latest \
  validator full -relaxed /tmp/src
```

### Runtime Testing (VALIDATE_WITH_DISPATCHER equivalent)

```bash
docker run -d -p 8080:80 \
  -v $PWD/dispatcher/src:/etc/httpd/conf.d \
  adobe/aem-ethos-dispatcher-publish:latest

# Test endpoints: run curl with Host: www.example.com against the HTTP port you published (-p hostPort:containerPort).

# Check logs
docker logs <container-id>
```

---

## STEP 5: ADDITIONAL RUNTIME ISSUES

### Apache Startup Failures (VALIDATE_WITH_DISPATCHER)

- Check for syntax errors: `httpd -t`
- Review vhost configuration
- Verify include files exist
- Check rewrite rule syntax

### Rewrite Rule Errors

```apache
# Enable rewrite logging
LogLevel warn rewrite:trace3

# Proper rule syntax
RewriteEngine On
RewriteCond %{HTTP_HOST} ^example\.com [NC]
# Example internal rewrite (adjust paths; for external redirects see mod_rewrite docs)
RewriteRule ^/old/(.*)$ /new/$1 [L]
```

### Filter Rules Too Restrictive

```apache
/filter {
  # Deny by default (security)
  /0000 { /type "deny" /url "*" }
  
  # Allow necessary paths
  /0001 { /type "allow" /url "/content/*" }
  /0002 { /type "allow" /url "/etc.clientlibs/*" }
}
```

---

## EXIT CODE QUICK REFERENCE

| Exit Code | Issue | Fix |
|-----------|-------|-----|
| 441 | Missing opt-in | Create `opt-in/USE_SOURCES_DIRECTLY` |
| 11 + trace8 | Excessive log | Change to `LogLevel warn` |
| 11 + LoadModule | Forbidden directive | Remove LoadModule lines |
| 11 + syntax | Dispatcher syntax | Fix .any file syntax |
| 11 + immutable | File modified | Revert base config files |
| 39 | Timeout | Contact Adobe Support |
| SCRIPT_ERROR | Service issue | Contact Adobe Support |

---

## NEXT STEPS

1. Apply the specific fix for your error code/exit code
2. Test locally with Dispatcher SDK
3. Commit and push changes
4. Trigger new pipeline execution
5. If issue persists, review validation phase output for additional details

**For service/infrastructure issues (SCRIPT_ERROR):**  
Contact Adobe Support with the error details and execution ID.
