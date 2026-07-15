# Dispatcher Validation Error Patterns and Remediation

> Reference guide for analyzing dispatcher_validation.log from web-tier pipeline codeQuality step failures.
> 
> This guide covers common dispatcher configuration validation errors caught during the CODE_QUALITY phase.

---

## Error Pattern Categories

### 1. Filter Rule Syntax Errors

**Pattern in logs:**
```
[ERROR] Invalid filter rule syntax at line {N} in {file}:
[ERROR]   /0010 { /type "deny" /url "/content/*" /selectors '(feed|rss|pages)' }
[ERROR]   Single quotes are not valid - use double quotes for selector patterns
```

**Diagnosis:**
Dispatcher .any files require double quotes for all string values. Single quotes cause parsing failures.

**Remediation Steps:**
1. Open `conf.dispatcher.d/filters/{file}.any`
2. Navigate to line {N}
3. Replace all single quotes with double quotes:
   ```apache
   # Bad
   /selectors '(feed|rss)'
   
   # Good
   /selectors "(feed|rss)"
   ```
4. Validate locally: `docker run -it -v $PWD/src:/tmp/src adobe/aem-ethos-dispatcher-publish:latest validator full -relaxed /tmp/src`
5. Commit and push

---

### 2. Cache Rule Conflicts

**Pattern in logs:**
```
[ERROR] Cache rule conflict detected:
[ERROR]   /0001 { /glob "*" /type "deny" } conflicts with /0050 { /glob "*.html" /type "allow" }
[ERROR]   Deny-all rule at position 1 will block all subsequent allow rules
```

**Diagnosis:**
When a deny-all rule (`/glob "*" /type "deny"`) appears before specific allow rules, the deny takes precedence and blocks everything.

**Remediation Steps:**
1. Open `conf.dispatcher.d/cache/rules.any`
2. Reorder rules: specific allow rules BEFORE general deny rules
3. Correct structure:
   ```apache
   /rules {
     # Allow specific patterns first
     /0001 { /glob "*.html" /type "allow" }
     /0002 { /glob "*.json" /type "allow" }
     # Deny everything else last
     /0999 { /glob "*" /type "deny" }
   }
   ```
4. Rule numbering determines evaluation order (lower numbers evaluated first)
5. Test locally and redeploy

---

### 3. RewriteRule Redirect Loops

**Pattern in logs:**
```
[WARN] RewriteRule at line {N} may cause redirect loop:
[WARN]   RewriteRule ^/(.*)$ /content/mysite/$1 [PT,L]
```

**Diagnosis:**
The rewrite pattern matches its own output, causing infinite recursion.

**Remediation Steps:**
1. Open `conf.d/rewrites/rewrite.rules`
2. Navigate to line {N}
3. Add a condition to prevent loop:
   ```apache
   # Bad - loops forever
   RewriteRule ^/(.*)$ /content/mysite/$1 [PT,L]
   
   # Good - only rewrites if not already in /content/
   RewriteCond %{REQUEST_URI} !^/content/
   RewriteRule ^/(.*)$ /content/mysite/$1 [PT,L]
   ```
4. Test with: `curl -I http://localhost:8080/test -H "Host: mysite.com"`
5. Commit and push

---

### 4. Missing or Invalid Virtual Host Configuration

**Pattern in logs:**
```
[ERROR] Virtual host configuration missing required ServerName directive
[ERROR] File: conf.d/enabled_vhosts/mysite.vhost
[ERROR] Apache cannot start without a valid ServerName
```

**Diagnosis:**
Every virtual host file must declare a ServerName directive for Apache to route requests correctly.

**Remediation Steps:**
1. Open `conf.d/enabled_vhosts/mysite.vhost`
2. Add ServerName directive inside `<VirtualHost *:80>`:
   ```apache
   <VirtualHost *:80>
     ServerName www.mysite.com
     ServerAlias mysite.com
     # ... rest of config
   </VirtualHost>
   ```
3. Ensure ServerName matches your domain
4. Test locally: `docker run -d -p 8080:80 -v $PWD/src:/etc/httpd/conf.d adobe/aem-ethos-dispatcher-publish:latest`
5. Verify: `curl -H "Host: www.mysite.com" http://localhost:8080/`

---

### 5. Immutable File Modifications

**Pattern in logs:**
```
[ERROR] Immutable file 'conf.d/dispatcher_vhost.conf' has been changed
[ERROR] Base configuration files cannot be modified in flexible mode
```

**Diagnosis:**
AEM as a Cloud Service provides base configuration files that must not be edited. Customizations go in customer-editable directories.

⚠️ **Read the severity carefully — the immutable-file line is often a non-blocking WARNING, not a failing error.** The validator can emit
`"Mutation of immutable files was detected - these changes will be overwritten at runtime"` alongside an unrelated syntax failure (e.g. an "entry not recognized" error) in the same run. That message is a **warning** — the customer's changes to the immutable file are simply overwritten at runtime and did not fail the build. Before presenting it as the root cause, check what the actual **FAILED status / exit code** is. If a syntax error alone explains exit 11, lead with that fix and mention the immutable-file mutation only as a **secondary, non-blocking note** — never as a co-primary or equal-weight cause.

The remediation below still applies when you *do* want to move edits into supported locations, but do NOT block on it if the build actually failed on a syntax error elsewhere in the same run.

**Immutable Files:**
- `conf.d/dispatcher_vhost.conf`
- `conf.dispatcher.d/dispatcher.any`
- `conf.dispatcher.d/cache/default_invalidate.any`

**Remediation Steps:**
1. Revert the immutable file:
   ```bash
   cd dispatcher/src
   git checkout origin/main -- conf.d/dispatcher_vhost.conf
   git commit -m "Revert immutable file modifications"
   ```
2. Move customizations to allowed locations:
   - Virtual hosts → `conf.d/enabled_vhosts/*.vhost`
   - Rewrites → `conf.d/rewrites/*.rules`
   - Cache rules → `conf.dispatcher.d/enabled_farms/*.farm`
   - Filters → `conf.dispatcher.d/filters/*.any`
3. Push changes

---

### 6. Forbidden Directives

**Pattern in logs:**
```
[ERROR] LoadModule directive not allowed in customer configuration
[ERROR] Listen directive not allowed - port binding is platform-managed
```

**Diagnosis:**
Certain Apache directives are platform-managed and cannot be set in customer config.

**Forbidden Directives:**
- `LoadModule` — modules pre-loaded by platform
- `Listen` — port binding controlled by platform
- `ServerRoot` — directory structure is fixed
- `User` / `Group` — process ownership managed by platform
- `PidFile` — process management is platform-controlled

**Remediation Steps:**
1. Search for forbidden directives:
   ```bash
   cd dispatcher/src
   grep -r "LoadModule\|Listen\|ServerRoot\|User\|Group\|PidFile" conf.d/ conf.dispatcher.d/
   ```
2. Remove forbidden directives
3. For module checks, use conditional syntax:
   ```apache
   # Don't load module yourself
   # LoadModule dispatcher_module modules/mod_dispatcher.so
   
   # Check if module is loaded
   <IfModule dispatcher_module>
     # dispatcher config here
   </IfModule>
   ```
4. Commit and push

---

### 7. Invalid Glob Patterns

**Pattern in logs:**
```
[ERROR] Invalid glob pattern in filter rule: /url "*content*"
[ERROR] Glob patterns must start with * or / or be a valid regex
```

**Diagnosis:**
Glob patterns in dispatcher.any files follow specific syntax rules. Invalid patterns cause parsing failures.

**Valid Glob Pattern Rules:**
- Start with `*` for wildcard: `"*.html"`, `"*/content/*"`
- Start with `/` for paths: `"/content/mysite/*"`
- Use `?` for single char: `"/page?.html"`
- No middle wildcards without proper escaping: `"*content*"` is invalid

**Remediation Steps:**
1. Open the file specified in error
2. Fix glob pattern:
   ```apache
   # Bad
   /url "*content*"
   
   # Good
   /url "*/content/*"
   /url "/content/*"
   ```
3. Test pattern matches expected URLs
4. Redeploy

---

### 8. Missing Dispatcher Properties

**Pattern in logs:**
```
[ERROR] Required property /hostname missing in render definition
[ERROR] File: conf.dispatcher.d/enabled_farms/mysite.farm line 45
```

**Diagnosis:**
Render definitions require specific properties. Missing properties cause dispatcher startup failures.

**Required Render Properties:**
- `/hostname` — AEM publish hostname
- `/port` — AEM publish port (typically 4503)

**Remediation Steps:**
1. Open `conf.dispatcher.d/enabled_farms/mysite.farm`
2. Navigate to line 45 (render definition)
3. Ensure all required properties are present:
   ```apache
   /renders {
     /rend01 {
       /hostname "127.0.0.1"
       /port "4503"
       /timeout "0"
     }
   }
   ```
4. Validate syntax and redeploy

---

### 9. "Entry Not Recognized" — the reported line is a symptom, not the verdict (DIFFERENTIAL)

**Pattern in logs:**
```
Dispatcher configuration validation failed:
/tmp/dispatcher/unzippedConfiguration/conf.dispatcher.d/filters/filters.any:43: entry not recognized: 'enableSpecialMode'
  /tmp/dispatcher/unzippedConfiguration/conf.dispatcher.d/filters/filters.any:45: entry not recognized: '0202'
ERROR: '11 TEST_FAILURE dispatcher validator failed'
```

**Diagnosis:**
`entry not recognized: 'X'` means the parser hit token `X` in a scope where `X` was not a legal entry. `X` is **where parsing broke, not necessarily what is wrong**. The dispatcher `.any` format is brace-scoped — a single unbalanced `{` earlier in the file changes the scope every later entry is read in. There are **two distinct root causes**, told apart from the **shape of the reported token `X`** (no file access needed for the first call):

**Case A — `X` looks like a normally-VALID entry** (numbered rule like `/0202`, or a standard key like `/type`, `/url`, `/glob`, `/method`, `/selectors`):

A valid entry reported as "not recognized" is the classic sign of **brace-scope corruption** — a `{` opened earlier was never closed, so the parser is still inside the wrong block when it reaches `X`. **Do NOT tell the user to delete or rename `X` — that will not clear the validator, and the pipeline fails again on retry.**

Fix:
1. Open the reported file (e.g. `conf.dispatcher.d/filters/filters.any`).
2. Count `{` vs `}` from the top down to the reported line.
3. Scan **upward** from the reported line for the block missing its closing `}`.
4. Add the missing brace.

**Case A fallback — brace balance already checks out.** If `{` / `}` counts up to the reported line balance and `X` is still a valid dispatcher token, the token may be in the **wrong block**. Verify `X` belongs in the current section's schema — e.g. `/hostname` and `/port` are valid but only inside `/renders/rendNN { ... }`, they will report as "not recognized" if placed in a `/filter` block. Move the entry to the block it belongs in.

**Case B — `X` is a NON-STANDARD word** (e.g. `enableSpecialMode`, a typo'd key, a property with no leading `/`):

This is a **genuinely-invalid directive**. No brace change will make it valid. Remove `X`, or replace it with the correct dispatcher directive.

**When multiple `entry not recognized` lines appear in one run**, do NOT assume they are all one bug OR all separate bugs. **Classify each token by shape:**

- An unclosed brace can misreport several VALID entries at once — one brace fix clears them together.
- But any NON-STANDARD keyword in the list is its own genuine defect and must be fixed on its own.
- Fixing the brace alone will not clear a genuinely-invalid keyword, and vice-versa — address both.

Only conclude the reported entry itself is fine once **brace balance up to that line is confirmed** and **the token is a recognized dispatcher entry in this block**.

**Worked example** (real production failure, `filters.any:43 'enableSpecialMode'` + `:45 '0202'`):

- `'0202'` — shape: valid numbered rule → **Case A** (unclosed brace above line 45; do NOT delete `/0202`).
- `'enableSpecialMode'` — shape: non-standard word → **Case B** (invalid directive; remove it).

**Both** must be fixed for the pipeline to pass. Fixing only the brace leaves `enableSpecialMode` failing; fixing only `enableSpecialMode` leaves the scope wrong so `/0202` still reports as unrecognized.

---

## Priority Guidelines

When multiple errors exist:
1. **Syntax errors** — fix first (block parsing)
2. **Configuration errors** — fix second (block startup)
3. **Rule conflicts** — fix third (affect runtime behavior)
4. **Warnings** — address last (optimization/best practices)

---

## Local Testing Commands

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

# Test endpoints
curl -I http://localhost:8080/ -H "Host: www.example.com"

# Check logs
docker logs <container-id>
```

---

## Additional Resources

- AEM Dispatcher Documentation: Experience League → AEM as a Cloud Service → Dispatcher
- Flexible Mode Configuration: Cloud Manager → Pipelines → Source Code → Code Location
- Dispatcher SDK: Available in AEM SDK downloads for local validation
