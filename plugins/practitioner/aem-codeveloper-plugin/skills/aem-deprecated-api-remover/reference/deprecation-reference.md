# Deprecation Reference

Complete inventory of deprecated and removed AEM as a Cloud Service APIs and features,
sourced from https://experienceleague.adobe.com/en/docs/experience-manager-cloud-service/content/release-notes/deprecated-removed-features

> **Last verified:** July 15, 2026. Review this file when Adobe publishes new enforcement dates.

## How enforcement scope is determined at runtime

The skill only fixes APIs whose enforcement deadline has **already passed** on the day it runs.
Each entry in `configs/deprecated-imports.json` and `configs/deprecated-dependencies.json`
carries a `deadline_iso: "YYYY-MM-DD"` field. The Python scripts compare that date to today
and skip any rule whose deadline is in the future. Re-running the skill after a deadline passes
will automatically pick up newly active rules with no config changes required.

## Enforcement Timeline

Cloud Manager enforces compliance with escalating penalties. The Feb 26, 2026 removal wave
already went through the full escalation cycle:

| Date | Enforcement | Status |
|---|---|---|
| **Jan 26, 2026** | Notification emails sent for the Feb 26, 2026 removal wave | PAST |
| **Feb 26, 2026** | Cloud Manager pipelines pause at Code Quality step | **PAST — already enforced** |
| **April 14, 2026** | Pipelines fail; deployments blocked | **PAST — already enforced** |
| **July 23, 2026** | Environments stop receiving critical Adobe updates | Upcoming (imminent) |
| **March 31, 2027** | Extended deprecated API set: XSS APIs, Tika, Handlebars, BSON, fileupload, smartcontent, OpenNLP, predicate API, mailer.commons, httpcache, webdav.client.methods, and more | Upcoming |
| **Dec 31, 2027** | commons-lang v2, commons-collections v3, org.json, sling.runmode, sling.commons.json, osgi.service.http | Upcoming (tentative) |

## Java Runtime

- **Java 11 runtime**: Deprecated; enforcement deadline was March 29 / May 29, 2025 (past).
- **Java 21**: Required runtime for AEM as a Cloud Service.
- Code may still be built targeting Java 11 (Java 17 and 21 are also valid build targets), but
  the runtime is Java 21.

## Java API Deprecations

The `Deprecated` column shows when Adobe marked the API for deprecation. The `Deadline` column
is the enforcement removal date the skill compares against `today` via `deadline_iso`.

### CRITICAL — Already enforced (removal wave Feb 26, 2026)

| Deprecated | Deprecated on | Replace with | Notes |
|---|---|---|---|
| `org.apache.sling.commons.auth.*` | 2015 | `org.apache.sling.auth` / `org.apache.sling.auth.spi` | Package renamed |
| `org.eclipse.jetty.*` | 5/27/2021 | Third-party Jetty 9.4.54+ bundles or remove | 24+ package variants |
| `com.mongodb.*` | 5/27/2021 | `org.mongodb:mongo-java-driver:3.12.7` (explicit dep) | 30+ package variants; not supported in Cloud Service |
| `org.apache.abdera.*` | 7/29/2021 | Third-party XML/Atom libraries | Apache Abdera retired since 2017 |
| `org.apache.felix.http.whiteboard` | 1/27/2022 | OSGi Http Whiteboard (`org.osgi.service.servlet.*`) | API changed |
| `org.apache.cocoon.xml.dom` / `org.apache.cocoon.xml.sax` | 1/27/2022 | JDK XML APIs (`javax.xml.*`, `org.w3c.dom.*`) | |
| `ch.qos.logback.*` | 1/27/2022 | Remove entirely | Internal Logback API not supported |
| `org.slf4j.spi` | 1/27/2022 | Remove usage | Update ACS AEM Commons ≥ 6.17.2 |
| `org.slf4j.event` | 4/11/2022 | Remove usage | Not supported in Cloud Service |
| `org.apache.log4j.*` (Log4j 1.x) | 1/27/2022 | SLF4J (`org.slf4j.*`) or Log4J 2.x | End of life since 2015 |
| `org.apache.felix.webconsole.*` | 4/30/2021 | Remove | Webconsole unavailable in Cloud Service |
| `com.google.common.*` (Guava Core) | 5/15/2023 | JDK collections / Apache Commons Collections 4, or add `com.google.guava:guava:33.4.8-jre` explicitly | |
| `com.drew.*` | 9/17/2024 | Asset Compute / Apache POI / Apache Tika | Image/video metadata extraction; manual replacement |
| `org.apache.jackrabbit.oak.plugins.memory` | 9/23/2024 | Remove | Internal Oak API; not for customer use |

### HIGH — Deadline March 31, 2027 (`deadline_iso: "2027-03-31"`)

| Deprecated | Deprecated on | Replace with | Notes |
|---|---|---|---|
| `org.bson.*` | 10/31/2022 | Remove; not supported in Cloud Service | Mongo driver must be provided explicitly |
| `com.day.cq.contentsync.handler.util` | 10/31/2022 | Apache Sling Builders | Manual replacement needed |
| `com.adobe.granite.xss` | 12/12/2023 | `org.apache.sling.xss` | API mostly compatible |
| `com.day.cq.xss.*` (3 packages) | 12/12/2023 | `org.apache.sling.xss` | API mostly compatible |
| `com.day.cq.commons.predicate` | 6/1/2024 | `com.day.cq.commons.predicates` (add 's') | Package renamed |
| `com.github.jknack.handlebars.*` @ 4.0.5 | 7/10/2024 | Update to `4.3.0+` | Security fix |
| `org.apache.jackrabbit.oak.plugins.blob*` | 9/23/2024 | Remove | Internal Oak API; not for customer use |
| `com.day.cq.mailer.commons` | 11/30/2025 | Remove | Depends on deprecated commons-lang |
| `com.adobe.granite.httpcache.api` | 1/1/2026 | Remove | No longer supported |
| `org.apache.commons.fileupload.*` | 2/6/2026 | `javax.servlet.http.Part` (Official Servlet API) | Manual replacement needed |
| `org.apache.jackrabbit.webdav.client.methods` | 2/13/2026 | Remove | Not supported in Cloud Service |
| `org.apache.tika.*` (60+ packages) | 4/30/2026 | Newer Apache Tika version (customer-managed) | Bundled version outdated |
| `com.adobe.cq.smartcontent` | 6/30/2026 | Remove | Scheduled for removal |
| `opennlp.tools.*` (14 packages) | 6/30/2026 | Customer-managed OpenNLP version | Remove bundled; add own dependency |

### MEDIUM — Tentative Dec 31, 2027 deadline (`deadline_iso: "2027-12-31"`)

| Deprecated | Deprecated on | Replace with |
|---|---|---|
| `org.apache.sling.runmode` | 2015 | Remove; no replacement |
| `org.apache.commons.lang.*` (v2, 7 packages) | 4/30/2021 | `org.apache.commons.lang3` (v3) |
| `org.apache.commons.collections.*` (v3, 12 packages) | 4/30/2021 | `org.apache.commons.collections4` (v4) |
| `org.json` | 4/30/2021 | Apache Johnzon (`javax.json`) |
| `org.apache.sling.commons.json.*` (7 packages) | 5/15/2023 | Remove; use Jackson or Gson |
| `org.osgi.service.http` | 5/1/2024 | OSGi Servlet Whiteboard |

## OSGi Configurations — Unmodifiable

These PIDs are ignored by the platform. Config files targeting them should be removed from
the repo. The skill deletes them via `remove_unmodifiable_osgi_configs.py` using
`configs/unmodifiable-osgi-configs.json`.

### Enforcement Aug 31, 2025 (past) — all properties ignored

| PID | Deprecated on | Properties |
|---|---|---|
| `org.apache.sling.commons.log.LogManager` | 4/24/2025 | All |
| `org.apache.sling.commons.log.LogManager.factory.config` | 4/24/2025 | `org.apache.sling.commons.log.file`, `org.apache.sling.commons.log.pattern` |
| `org.apache.sling.jcr.davex.impl.servlets.SlingDavExServlet` | 2024 | All |
| `com.adobe.granite.toggle.impl.dev.DynamicToggleProviderImpl` | 6/3/2025 | All |
| `org.apache.http.proxyconfigurator` | 6/3/2025 | All |

### Long-standing unmodifiable PIDs

| PID |
|---|
| `com.day.cq.auth.impl.cug.CugSupportImpl` |
| `com.day.cq.jcrclustersupport.ClusterStartLevelController` |
| `com.adobe.granite.toggle.impl.ToggleRouterImpl` |
| `com.adobe.granite.toggle.monitor.systemproperty` |
| `org.apache.sling.engine.impl.log.RequestLoggerFilter` |
| `org.apache.sling.feature.apiregions.impl` |
| `org.apache.sling.feature.apiregions.factory` |
| `org.apache.sling.jcr.resource.internal.helper.jcr.BinaryDownloadUriProvider` |
| `com.adobe.cq.unifiedshell.impl.discovery.DiscoveryServlet` |
| `com.adobe.cq.unifiedshell.impl.ui.FrameErrorHandler` |
| `com.adobe.cq.unifiedshell.impl.config.UnifiedShellConfService` |
| `com.adobe.cq.unifiedshell.impl.config.RepositoryIdentifier` |

## Detection Tools

- **AEM as a Cloud Service SDK Build Analyzer Maven Plugin** (`aemanalyser-maven-plugin`):
  Identifies deprecated API usage locally before Cloud Manager validation.
- **ACS AEM Commons 6.17.2+** with `cloud` classifier: Addresses multiple deprecated
  dependencies automatically.
