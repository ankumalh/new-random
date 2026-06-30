# CONFIG Pipeline Deploy — Comprehensive Troubleshooting Guide

Source: AEM as a Cloud Service official documentation
Covers: CDN, LogForwarding, MaintenanceTasks, API config kinds

---

## STEP 1: WHAT CONFIG PIPELINES DEPLOY

Config pipelines (pipeline type: CONFIG) deploy YAML configuration files to AEM as a Cloud Service environments.

| kind value | What it configures |
|---|---|
| `CDN` | Traffic filters/WAF, request/response transforms, redirects, origin selectors, CDN error pages, CDN purge, basic auth, customer-managed CDN HTTP token |
| `LogForwarding` | Forwards AEM + CDN logs to Splunk, Datadog, Elasticsearch, Azure Blob Storage, HTTPS, Sumo Logic, New Relic, Dynatrace |
| `MaintenanceTasks` | Version purge + audit log purge policies |
| `API` | Registers Adobe Developer Console client IDs with AEM environments |

---

## STEP 2: REQUIRED REPOSITORY STRUCTURE

ALL config files MUST be placed under a top-level folder named `/config` (or similar). The pipeline's "Code Location" must point to that folder.

**OPTION A — Single file for all environments:**
```
/config
  cdn.yaml
  logForwarding.yaml
```

**OPTION B — Separate file per environment (envTypes suffix convention):**
```
/config
  cdn-dev.yaml     ← metadata: envTypes: ["dev"]
  cdn-stage.yaml   ← metadata: envTypes: ["stage"]
  cdn-prod.yaml    ← metadata: envTypes: ["prod"]
```

**OPTION C — Folder per environment (use one pipeline per environment):**
```
/config/dev
  cdn.yaml
/config/prod
  cdn.yaml
```

> **KEY RULE:** The YAML file must contain a valid `kind` property. Folder and file names below `/config` are arbitrary, but the kind determines which configuration type is applied.

---

## STEP 3: REQUIRED YAML HEADER (ALL CONFIG FILES)

Every config YAML MUST begin with:

```yaml
kind: "CDN"           # Required. One of: CDN, LogForwarding, MaintenanceTasks, API
version: "1"          # Required. Always "1" (string, not integer)
metadata:             # Optional. Controls which env types receive this config.
  envTypes: ["dev", "stage", "prod"]   # Omit to apply to ALL env types
data:                 # Required. The actual configuration payload.
  ...
```

**COMMON MISTAKES:**
- Missing `kind` or `version` → deploy will fail immediately
- Wrong kind casing: `"cdn"` instead of `"CDN"`, `"logforwarding"` instead of `"LogForwarding"`
- `version` as integer (`1`) instead of string (`"1"`)
- `envTypes` only lists `"dev"` but pipeline runs against stage/prod → config silently not applied (this is not an error, but config won't be active on environments not in the list)

---

## STEP 4: SECRETS / ENVIRONMENT VARIABLES

Secrets are NEVER stored in YAML files. Reference them with `${{VAR_NAME}}` syntax:

```yaml
token: "${{SPLUNK_TOKEN}}"
```

**TWO TYPES OF SECRETS — cannot mix them for the same configuration:**

**PIPELINE SECRET VARIABLES (preferred):**
- Configured in Cloud Manager → Pipeline → Edit → Variables tab
- Type = Secret, Step Applied = Deploy
- Deployed together with the config in the same pipeline run

**ENVIRONMENT SECRET VARIABLES:**
- Configured in Cloud Manager → Environment → Variables
- Type = Secret, Service Applied = All
- Must be deployed BEFORE the pipeline runs (not synchronized with pipeline)
- Must NOT be removed while still referenced in any config file

**COMMON MISTAKES WITH SECRETS:**
- Secret reference inside a string: `"Token ${{MY_TOKEN}}"` → WON'T WORK. Secrets cannot be interpolated inside longer strings; the entire value must be the reference.
- Deleting the environment variable while it is still referenced in the config → causes CDN config update failures and domain/certificate update failures
- Using environment secrets when pipeline secrets are defined for the deploy step → pipeline secrets take precedence; mixing the two is unsupported

**ROTATING SECRETS (do this to update credentials safely):**
1. Create a NEW secret with a new name (e.g., `${{CDN_EDGEKEY_061826}}`)
2. Add the new secret as `edgeKey2` alongside the existing `edgeKey1`
3. Deploy the config → both keys are now valid simultaneously
4. Remove the old key (`edgeKey1`) from the config and deploy again
5. Delete the old environment variable from Cloud Manager

---

## STEP 5: CDN CONFIGURATION FAILURES (kind: "CDN")

The CDN kind covers traffic filters, request/response transforms, redirects, origin selectors, CDN error pages, purge API, customer-managed CDN token, basic auth.

### ISSUE: Invalid rule name
Rule names: max 64 chars, alphanumerics and hyphens ONLY. No underscores, spaces, dots.
```yaml
# BAD
- name: "block_malicious traffic.v2"
# GOOD
- name: "block-malicious-traffic-v2"
```

### ISSUE: WAF flags used without WAF-DDoS Protection license enabled
`wafFlags` (SQLI, XSS, ATTACK, etc.) require the Extended Security license AND WAF-DDOS Protection must be checked on the Security tab in Cloud Manager. Licensing alone does NOT activate WAF — the feature must be toggled on.

```yaml
# This will fail to deploy or have no effect if WAF is not enabled:
action:
  type: block
  wafFlags: [SQLI, XSS]
```

Fix: Cloud Manager → Programs → Edit Program → Security tab → enable WAF-DDOS Protection.

### ISSUE: Origin selector using .adobeaemcloud.com domain (FORBIDDEN)
You cannot proxy directly to an `adobeaemcloud.com` domain — this causes request loops.

```yaml
# BAD — will be rejected:
origins:
  - name: my-aem
    domain: publish-p12345-e67890.adobeaemcloud.com
# GOOD — install a custom domain and use that:
origins:
  - name: my-aem
    domain: aem-publish-origin.example.com
```

### ISSUE: Config file too large (>100KB cumulative)
The combined size of all configuration files (including traffic filter rules) CANNOT exceed 100KB.
Fix: Move large rule sets to the Apache/Dispatcher layer; simplify or split CDN rules.

### ISSUE: Invalid condition syntax (when clause)
Common getter names: `reqProperty` (path, url, method, tier, domain, clientIp, clientCountry, clientContinent, queryString, forwardedIp, forwardedDomain, clientRegion, clientAsNumber), `reqHeader`, `queryParam`, `reqCookie`, `postParam`, `var`

Common predicates: `equals`, `doesNotEqual`, `like`, `notLike`, `matches`, `doesNotMatch`, `in`, `notIn`, `exists`

`clientIp` only supports: `equals`, `doesNotEqual`, `in`, `notIn` (including CIDR ranges)

```yaml
# Simple condition
when: { reqProperty: path, equals: "/block/me" }
# Group condition — AND
when:
  allOf:
    - { reqProperty: tier, equals: publish }
    - { reqProperty: path, like: "/admin/*" }
# Group condition — OR
when:
  anyOf:
    - { reqProperty: clientIp, equals: "1.2.3.4" }
    - { reqProperty: clientIp, in: ["10.0.0.0/8"] }
```

### ISSUE: Rate limit rule using WAF flags
Rate limit rules (`rateLimit` property) CANNOT reference `wafFlags`. They are separate concepts.
Rate limit properties: `limit` (10–10000 req/sec per CDN POP), `window` (1, 10, or 60 sec), `penalty` (60–3600 sec), `count` (all/fetches/errors), `groupBy` (array of getters).

### EDGE DELIVERY NOTE
Edge Delivery config pipelines deploy directly to ALL domain mappings for the EDS site. There are no dev/stage/prod tiers. Only use `envTypes: ["prod"]` or omit `envTypes` entirely. For the `tier` reqProperty, only the value `publish` should be used in conditions.

### WORKING CDN CONFIG EXAMPLE — traffic filters + rate limiting

```yaml
kind: "CDN"
version: "1"
metadata:
  envTypes: ["dev", "stage", "prod"]
data:
  trafficFilters:
    rules:
      - name: "block-sensitive-path"
        when:
          allOf:
            - { reqProperty: tier, equals: publish }
            - { reqProperty: path, equals: "/block/me" }
        action:
          type: block
      - name: "limit-requests-per-ip"
        when:
          reqProperty: tier
          equals: publish
        rateLimit:
          limit: 500
          window: 10
          count: all
          penalty: 300
          groupBy:
            - reqProperty: clientIp
        action: log
```

---

## STEP 6: LOG FORWARDING FAILURES (kind: "LogForwarding")

### ISSUE: Secret token / credential not configured before pipeline runs
Log forwarding tokens (Splunk, Datadog API key, Azure SAS token, etc.) MUST exist as Cloud Manager secret-type environment variables BEFORE the pipeline runs. Service Applied must be set to "All" so logs from author, publish, and preview are forwarded.

### ISSUE: Azure Blob Storage SAS token expired or misconfigured
Azure SAS tokens have an expiry date. If logs stop after previously working, check expiry.

Required SAS token settings:
- Allowed services: Blob (must be selected)
- Allowed resources: Object AND Container (both must be selected)
- Allowed permissions: Read, Write, Add, List, Create (all required)

### ISSUE: HTTPS log forwarding — URL does not start with https://
The `url` property MUST start with `https://` or validation fails. If no port is specified, port 443 is assumed.

Before the FIRST CDN log entry is sent, the HTTPS server must respond to:
`GET /.well-known/fastly/logging/challenge` → body: `*` → status: 200

### ISSUE: Splunk — firewall rejects connection due to token validation
Fastly performs an initial validation step with an intentionally invalid Splunk token. If a firewall terminates connections with invalid tokens, log delivery fails entirely. Fix: Ensure the firewall allows the initial validation handshake from Fastly.

### ISSUE: Non-standard port requires Advanced Networking
If the logging destination uses a non-standard port (not 443), Flexible Egress or Dedicated Egress Advanced Networking must be configured first. The port must then be declared explicitly in the `logForwarding.yaml`.

### WORKING LOG FORWARDING EXAMPLE — Splunk with per-section override

```yaml
kind: "LogForwarding"
version: "1"
data:
  splunk:
    default:
      enabled: true
      host: "splunk-host.example.com"
      token: "${{SPLUNK_TOKEN}}"
      index: "AEMaaCS"
    cdn:
      enabled: true
      token: "${{SPLUNK_TOKEN_CDN}}"
      index: "AEMaaCS_CDN"
    aem:
      enabled: true
```

**Supported destinations and their required fields:**
- `splunk`: host, token, index (optional: port, defaults to 443)
- `datadog`: host, token (optional: tags map)
- `elasticsearch` / `opensearch`: host, user, password (optional: pipeline, port)
- `azureBlob`: storageAccountName, container, sasToken
- `https`: url (must start with https://), authHeaderName, authHeaderValue
- `awsS3`: region, bucket, accessKey, secretAccessKey (AEM/Dispatcher only; CDN not yet supported)
- `sumoLogic`: collectorURL, privateKey, index
- `newRelic`: uri, apiKey (AEM/Dispatcher only; CDN not yet supported)
- `dynatrace`: environmentId, token (AEM/Dispatcher only; CDN not yet supported)

---

## STEP 7: MAINTENANCE TASKS FAILURES (kind: "MaintenanceTasks")

> **CRITICAL RULE:** Once you deploy a `versionPurge` or `auditLogPurge` node, you MUST keep it in the config forever. Removing it causes the config pipeline to fail. The config pipeline CANNOT remove a previously deployed purge configuration.

### ISSUE: Missing required properties — there are NO inherited defaults
ALL properties in `versionPurge` and `auditLogPurge` MUST be explicitly declared. If any required property is absent, the deploy will fail.

**versionPurge required properties:**
- `paths: ["/content"]` — must be `["/content"]`, no other value allowed
- `maximumAgeDays: <integer>` — 0 = disabled for age
- `maximumVersions: <integer>` — 0 = no limit on version count
- `minimumVersions: <integer>` — must be >= 1 (at least 1 version always kept)
- `retainLabelledVersions: <boolean>` — false recommended for repo optimization

**auditLogPurge required properties (all three types — replication, pages, dam):**
- `maximumAgeDays: <integer>`
- `contentPath: "/content"`
- `types: [<array of valid event type strings>]`

> NOTE: AEM Guides customers should NOT configure Version Purge.

### WORKING MAINTENANCE TASKS EXAMPLE

```yaml
kind: "MaintenanceTasks"
version: "1"
metadata:
  envTypes: ["dev"]
data:
  versionPurge:
    maximumVersions: 15
    maximumAgeDays: 20
    paths: ["/content"]
    minimumVersions: 1
    retainLabelledVersions: false
  auditLogPurge:
    rules:
      - replication:
          maximumAgeDays: 15
          contentPath: "/content"
          types: ["Activate", "Deactivate", "Delete", "Test", "Reverse", "Internal Poll"]
      - pages:
          maximumAgeDays: 15
          contentPath: "/content"
          types: ["PageCreated", "PageModified", "PageMoved", "PageDeleted",
                  "VersionCreated", "PageRestored", "PageValid", "PageInvalid"]
      - dam:
          maximumAgeDays: 15
          contentPath: "/content"
          types: ["ASSET_EXPIRING", "METADATA_UPDATED", "ASSET_EXPIRED", "ASSET_REMOVED",
                  "RESTORED", "ASSET_MOVED", "ASSET_VIEWED", "ASSET_CREATED",
                  "ASSET_PUBLISHED", "ORIGINAL_UPDATED", "RENDITION_DOWNLOADED", "REJECTED"]
```

**Property interaction rules:**
- `maximumAgeDays=30`, `maximumVersions=10`, `minimumVersions=2` → On day 23 with 11 versions: oldest version purged (exceeds `maximumVersions=10`). On day 31 with 5 versions: only 3 purged (`minimumVersions=2` preserved).
- `maximumVersions=0` means no limit on number of versions (age-only purge)

---

## STEP 8: API CLIENT ID REGISTRATION FAILURES (kind: "API")

Used to scope Adobe Developer Console API projects to specific AEM environments. Required for OpenAPI-based AEM APIs that need authentication.

**COMMON MISTAKES:**
- Wrong kind value: using `"CDN"` instead of `"API"`
- Invalid tier names: only `author`, `publish`, `preview` are valid
- Client IDs from the wrong Adobe Developer Console project

### WORKING API CLIENT ID EXAMPLE

```yaml
kind: "API"
version: "1"
data:
  allowedClientIDs:
    author:
      - "<client_id_from_adc_project>"
    publish:
      - "<client_id_from_adc_project>"
    preview:
      - "<client_id_from_adc_project>"
```

> Note: Full Stack pipelines and Web Tier pipelines do NOT deploy config files. Only targeted deployment config pipelines (or RDE CLI tooling) deploy these files.

---

## QUICK DIAGNOSIS — MATCH ERROR TO FIX

| Error / symptom in logs | Likely cause & fix |
|---|---|
| `"kind is required"` / `"version is required"` | Missing header fields — add `kind` and `version` |
| `"Invalid kind value"` | Wrong casing — use `CDN`, `LogForwarding`, etc. |
| `"rule name contains invalid characters"` | Rule name has underscores/spaces — use hyphens only |
| `"domain must not contain .adobeaemcloud.com"` | Origin selector — use custom domain instead |
| `"configuration file exceeds 100KB"` | File too large — simplify rules or move to Dispatcher |
| `"secret variable not found"` / `"${{VAR}}"` | CM environment variable missing — create it first |
| `"Secret references are not interpolated"` | Secret inside a string — use it as the full value |
| `"Cannot remove versionPurge"` / purge node error | Tried to delete purge config — must keep it forever |
| `"all properties must be defined"` | MaintenanceTasks has missing required fields |
| WAF rules deploy but don't block | WAF-DDoS Protection not enabled in CM Security tab |
| Logs stop forwarding after working previously | Azure SAS token expired or env variable removed |
| HTTPS log forwarding never delivers first log | Missing `/.well-known/fastly/logging/challenge` endpoint |
| Config silently not applied on stage/prod | `envTypes` only includes `"dev"` — extend the list |

---

## NEXT STEPS

1. Validate YAML syntax locally: `yq cdn.yaml` (or `yq logForwarding.yaml`, etc.)
2. Verify all referenced secret variables exist in Cloud Manager before re-running
3. Confirm the pipeline's "Code Location" points to the folder containing `/config`
4. Redeploy the config pipeline after fixing the YAML
5. If the issue persists or involves a service-level error, contact Adobe Support with the execution ID

**For WAF-specific issues (flags not working, CVE questions):**
Contact Adobe Support — WAF flag enablement and CVE rules are managed by Adobe.
