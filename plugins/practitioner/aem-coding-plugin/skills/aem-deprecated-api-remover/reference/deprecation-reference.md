# Deprecation Reference

Complete inventory of deprecated and removed AEM as a Cloud Service APIs and features,
sourced from https://experienceleague.adobe.com/en/docs/experience-manager-cloud-service/content/release-notes/deprecated-removed-features

> **Last verified:** June 22, 2026. Review this file when Adobe publishes new enforcement dates.

## How enforcement scope is determined at runtime

The skill only fixes APIs whose enforcement deadline has **already passed** on the day it runs.
Each entry in `configs/deprecated-imports.json` and `configs/deprecated-dependencies.json`
carries a `deadline_iso: "YYYY-MM-DD"` field. The Python scripts compare that date to today
and skip any rule whose deadline is in the future. Re-running the skill after a deadline passes
will automatically pick up newly active rules with no config changes required.

## Enforcement Timeline

Cloud Manager enforces compliance with escalating penalties:

| Date | Enforcement | Status |
|---|---|---|
| **Feb 26, 2026** | Pipelines pause during code quality checks | **PAST — already enforced** |
| **April 14, 2026** | Pipelines fail; deployments blocked | **PAST — already enforced** |
| **July 23, 2026** | Environments stop receiving critical Adobe updates | Upcoming |
| **March 31, 2027** | Extended deprecated API set: XSS APIs, Tika, Handlebars, BSON, fileupload, smartcontent, OpenNLP, predicate API, and more | Upcoming |
| **Dec 31, 2027** | commons-lang v2, commons-collections v3, org.json, sling.runmode, sling.commons.json, osgi.service.http | Upcoming (tentative) |

## Java API Deprecations

### CRITICAL — Already Enforced (deployments blocked since April 14, 2026)

| Deprecated | Replace with | Notes |
|---|---|---|
| `org.apache.sling.commons.auth.*` | `org.apache.sling.auth` / `org.apache.sling.auth.spi` | Package renamed |
| `org.eclipse.jetty.*` | Third-party Jetty 9.4.54+ bundles | Or remove if not needed |
| `com.mongodb.*` | `org.mongodb:mongo-java-driver:3.12.7` | Explicit dependency required |
| `org.apache.abdera.*` | Third-party XML/Atom libraries | Full replacement needed |
| `org.apache.felix.http.whiteboard` | OSGi Http Whiteboard (`org.osgi.service.servlet.*`) | API changed |
| `ch.qos.logback.*` | Remove entirely | Not supported in Cloud Service |
| `org.slf4j.spi` / `org.slf4j.event` | Remove usage | Update ACS AEM Commons ≥ 6.17.2 |
| `org.apache.log4j.*` | SLF4J (`org.slf4j.*`) | Or Log4J 2.x |
| `com.google.common.*` (Guava) | JDK collections / Apache Commons Collections 4 | Or add `guava:33.4.8-jre` explicitly |
| `org.apache.cocoon.xml.*` | JDK XML APIs (`javax.xml.*`, `org.w3c.dom.*`) | |
| `org.apache.felix.webconsole.*` | Remove | Webconsole unavailable in Cloud Service |
| `com.drew.*` | Asset Compute / Apache POI / Apache Tika | Image/video metadata extraction; manual replacement |
| `org.apache.jackrabbit.oak.plugins.memory` | Remove | Internal Oak API; not for customer use |

### HIGH — Deadline March 31, 2027 (`deadline_iso: "2027-03-31"`) — active when today >= 2027-03-31

| Deprecated | Replace with | Notes |
|---|---|---|
| `com.adobe.granite.xss` | `org.apache.sling.xss` | API mostly compatible |
| `com.day.cq.xss.*` | `org.apache.sling.xss` | API mostly compatible |
| `com.github.jknack.handlebars.*` @ 4.0.5 | Update to `4.3.0+` | Security fix |
| `org.apache.tika.*` | Newer Apache Tika version (customer-managed) | Current bundled version outdated |
| `org.bson.*` | Remove; not supported in Cloud Service | Mongo driver must be provided explicitly |
| `org.apache.jackrabbit.oak.plugins.blob*` | Remove | Internal Oak API; not for customer use |
| `com.day.cq.contentsync.handler.util` | Apache Sling Builders | Manual replacement needed |
| `com.day.cq.mailer.commons` | Remove; transitively depends on deprecated commons-lang | |
| `com.adobe.granite.httpcache.api` | Remove | No longer supported |
| `org.apache.jackrabbit.webdav.client.methods` | Remove | Not supported in Cloud Service |
| `org.apache.commons.fileupload.*` | `javax.servlet.http.Part` (Official Servlet API) | Manual replacement needed |
| `com.adobe.cq.smartcontent` | Remove | Scheduled for removal |
| `opennlp.tools.*` | Customer-managed OpenNLP version | Remove bundled; add own dependency |

### MEDIUM — 2027 Deadlines (tentative) — active when today >= deadline_iso

| Deprecated | Deadline | `deadline_iso` | Replace with |
|---|---|---|---|
| `com.day.cq.commons.predicate` | March 31, 2027 | `2027-03-31` | `com.day.cq.commons.predicates` (add 's') |
| `org.apache.commons.lang` (v2) | Dec 31, 2027 | `2027-12-31` | `org.apache.commons.lang3` (v3) |
| `org.apache.commons.collections` (v3) | Dec 31, 2027 | `2027-12-31` | `org.apache.commons.collections4` (v4) |
| `org.json` | Dec 31, 2027 | `2027-12-31` | Apache Johnzon (`javax.json`) |
| `org.apache.sling.runmode` | Dec 31, 2027 | `2027-12-31` | Remove; no replacement |
| `org.apache.sling.commons.json.*` | Dec 31, 2027 | `2027-12-31` | Remove; use Jackson or Gson |
| `org.osgi.service.http` | Dec 31, 2027 | `2027-12-31` | OSGi Servlet Whiteboard |

## Architecture / Feature Deprecations

| Deprecated | Replacement | Auto-fixable? |
|---|---|---|
| JavaScript Use API (`use.js`) | Java Use API (`@Model` / `WCMUsePojo`) | No — new Java class needed |
| SPA Editor | Universal Editor or CF Editor | No — architectural migration |
| Content Fragments via Assets HTTP API | CF Delivery with OpenAPI | No — API client rewrite |
| DAM Asset Update workflow steps | Asset microservices | No — workflow config |
| Direct asset upload | Direct binary upload API | No — HTTP client changes |
| Template-based Content Fragments | Model-based structured fragments | No — content migration |
| ImageMagick workflow steps | Asset microservices | No — workflow config |
| FFmpeg transcoding | Dynamic Media | No — Cloud Manager config |
| YUI compression / minification | Google Closure Compiler | No — build config |
| Tree Replication UI | Manage Publication or Tree Activation workflow | No — UI usage |
| Service Account (JWT) credentials | OAuth Server-to-Server credentials | No — credential rotation |

## OSGi Configurations — Unmodifiable

These configs have no effect in Cloud Service. Remove them from the repo.

### Already unmodifiable (since Aug 31, 2025)

| PID | Properties |
|---|---|
| `org.apache.sling.commons.log.LogManager` | All |
| `org.apache.sling.jcr.davex.impl.servlets.SlingDavExServlet` | All |
| `com.adobe.granite.toggle.impl.dev.DynamicToggleProviderImpl` | All |
| `org.apache.http.proxyconfigurator` | All |

### Already unmodifiable

| PID |
|---|
| `com.day.cq.auth.impl.cug.CugSupportImpl` |
| `com.day.cq.jcrclustersupport.ClusterStartLevelController` |

## Detection Tools

- **AEM as a Cloud Service SDK Build Analyzer Maven Plugin**: Identifies deprecated API usage
  locally before Cloud Manager validation
- **ACS AEM Commons 6.17.2+** with `cloud` classifier: Addresses multiple deprecated
  dependencies automatically
