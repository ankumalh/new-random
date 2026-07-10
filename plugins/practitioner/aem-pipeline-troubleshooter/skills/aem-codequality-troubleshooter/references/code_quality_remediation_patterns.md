# Code Quality Remediation Patterns

## Common SonarQube Rules in AEM Projects

This guide provides AEM-specific remediation patterns for the most frequently encountered SonarQube rules in Cloud Manager pipelines.

---

## Resource Leaks

### java:S2095 — Resources should be closed
**Severity**: BLOCKER
**Type**: Bug

#### Pattern
Streams, connections, readers, writers, or other `AutoCloseable` resources are opened but never explicitly closed.

#### AEM-Specific Examples

**Example 1: InputStream from JCR Node**
```java
// ❌ BLOCKER issue
InputStream stream = resource.adaptTo(InputStream.class);
byte[] data = IOUtils.toByteArray(stream);
// stream never closed
```

**Remediation**:
```java
// ✅ Fixed with try-with-resources
try (InputStream stream = resource.adaptTo(InputStream.class)) {
    byte[] data = IOUtils.toByteArray(stream);
}
```

**Example 2: ResourceResolver Leak**
```java
// ❌ BLOCKER issue
@Reference
private ResourceResolverFactory resolverFactory;

public void doWork() {
    ResourceResolver resolver = resolverFactory.getServiceResourceResolver(authInfo);
    Resource res = resolver.getResource("/content/mysite");
    // resolver never closed → session leak
}
```

**Remediation**:
```java
// ✅ Fixed with try-with-resources
@Reference
private ResourceResolverFactory resolverFactory;

public void doWork() {
    try (ResourceResolver resolver = resolverFactory.getServiceResourceResolver(authInfo)) {
        Resource res = resolver.getResource("/content/mysite");
        // resolver auto-closed at block end
    } catch (LoginException e) {
        log.error("Failed to get resolver", e);
    }
}
```

**Example 3: ExecutorService Thread Pool**
```java
// ❌ BLOCKER issue
ExecutorService executor = Executors.newFixedThreadPool(10);
executor.submit(() -> doWork());
// executor never shutdown → thread pool leak
```

**Remediation**:
```java
// ✅ Fixed with shutdown in finally block
ExecutorService executor = Executors.newFixedThreadPool(10);
try {
    executor.submit(() -> doWork());
} finally {
    executor.shutdown();
    try {
        if (!executor.awaitTermination(60, TimeUnit.SECONDS)) {
            executor.shutdownNow();
        }
    } catch (InterruptedException e) {
        executor.shutdownNow();
        Thread.currentThread().interrupt();
    }
}
```

---

## Null Pointer Dereferences

### java:S2259 — Null pointers should not be dereferenced
**Severity**: CRITICAL
**Type**: Bug

#### AEM-Specific Examples

**Example 1: Resource Adaptation**
```java
// ❌ CRITICAL issue
String title = resource.adaptTo(ValueMap.class).get("jcr:title", String.class);
// NPE if adaptTo returns null
```

**Remediation**:
```java
// ✅ Fixed with null check
ValueMap props = resource.adaptTo(ValueMap.class);
String title = props != null ? props.get("jcr:title", String.class) : null;

// Or use Optional pattern
String title = Optional.ofNullable(resource.adaptTo(ValueMap.class))
    .map(vm -> vm.get("jcr:title", String.class))
    .orElse("Default Title");
```

**Example 2: Request Parameter Access**
```java
// ❌ CRITICAL issue
String path = request.getParameter("path");
if (path.startsWith("/content")) { // NPE if parameter is missing
    // ...
}
```

**Remediation**:
```java
// ✅ Fixed with null check
String path = request.getParameter("path");
if (path != null && path.startsWith("/content")) {
    // ...
}
```

---

## Deprecated API Usage

### java:S1874 — Deprecated code should not be used
**Severity**: MAJOR
**Type**: Code Smell

#### AEM-Specific Examples

**Example 1: Administrative ResourceResolver**
```java
// ❌ MAJOR issue (deprecated API)
@Reference
private ResourceResolverFactory resolverFactory;

ResourceResolver resolver = resolverFactory.getAdministrativeResourceResolver(null);
```

**Remediation**:
```java
// ✅ Fixed with service user
@Reference
private ResourceResolverFactory resolverFactory;

Map<String, Object> authInfo = Collections.singletonMap(
    ResourceResolverFactory.SUBSERVICE,
    "my-service-user"
);

try (ResourceResolver resolver = resolverFactory.getServiceResourceResolver(authInfo)) {
    // Use resolver
} catch (LoginException e) {
    log.error("Failed to get service resolver", e);
}
```

**Prerequisite**: Add service user mapping in `org.apache.sling.serviceusermapping.impl.ServiceUserMapperImpl.amended-myproject.xml`:
```xml
<?xml version="1.0" encoding="UTF-8"?>
<jcr:root xmlns:sling="http://sling.apache.org/jcr/sling/1.0" xmlns:jcr="http://www.jcp.org/jcr/1.0"
    jcr:primaryType="sling:OsgiConfig"
    user.mapping="[
        com.mycompany.myproject:my-service-user=my-service-user
    ]"/>
```

**Example 2: Deprecated Sling Adaptable Methods**
```java
// ❌ MAJOR issue
ModelFactory modelFactory = resource.adaptTo(ModelFactory.class);
```

**Remediation**:
```java
// ✅ Fixed with @OSGiService injection
@Model(adaptables = Resource.class)
public class MyModel {
    
    @OSGiService
    private ModelFactory modelFactory;
    
    // Use modelFactory
}
```

---

## SQL Injection

### java:S2077 — Values passed to SQL commands should be sanitized
**Severity**: CRITICAL
**Type**: Vulnerability

#### AEM-Specific Examples

**Example 1: JCR Query with String Concatenation**
```java
// ❌ CRITICAL vulnerability
String userInput = request.getParameter("search");
String query = "SELECT * FROM [cq:Page] WHERE [jcr:content/jcr:title] LIKE '%" + userInput + "%'";
Iterator<Resource> results = resolver.findResources(query, Query.JCR_SQL2);
```

**Remediation**:
```java
// ✅ Fixed with QueryBuilder API and sanitization
@Reference
private QueryBuilder queryBuilder;

String userInput = request.getParameter("search");
String sanitizedInput = Text.escapeIllegalJcrChars(userInput);

Map<String, String> predicates = new HashMap<>();
predicates.put("type", "cq:Page");
predicates.put("fulltext", sanitizedInput);
predicates.put("path", "/content/mysite");

Query query = queryBuilder.createQuery(PredicateGroup.create(predicates), session);
SearchResult result = query.getResult();
```

**Example 2: Direct JCR-SQL2 with User Input**
```java
// ❌ CRITICAL vulnerability
String category = request.getParameter("category");
String sql = "SELECT * FROM [nt:unstructured] WHERE category = '" + category + "'";
```

**Remediation**:
```java
// ✅ Fixed with XPath and proper escaping
String category = request.getParameter("category");
String escapedCategory = Text.escapeIllegalXpathSearchChars(category);
String xpath = "/jcr:root/content/mysite//element(*, nt:unstructured)[@category='" + escapedCategory + "']";
Iterator<Resource> results = resolver.findResources(xpath, Query.XPATH);
```

---

## Thread Safety Violations

### java:S2886 — Getters and setters should access the expected fields
**Severity**: MAJOR
**Type**: Bug

#### Example
```java
// ❌ MAJOR bug (copy-paste error)
private String firstName;
private String lastName;

public String getFirstName() {
    return firstName;
}

public String getLastName() {
    return firstName; // Bug: should return lastName
}
```

**Remediation**:
```java
// ✅ Fixed
public String getLastName() {
    return lastName;
}
```

---

### java:S2886 — "synchronized" should not be used on getters and setters
**Severity**: MAJOR
**Type**: Code Smell

#### AEM-Specific Example
```java
// ❌ MAJOR issue (unnecessary synchronization)
@Model(adaptables = Resource.class)
public class MyModel {
    private String title;
    
    public synchronized String getTitle() {
        return title;
    }
    
    public synchronized void setTitle(String title) {
        this.title = title;
    }
}
```

**Remediation**:
```java
// ✅ Fixed (Sling Models are request-scoped, not shared across threads)
@Model(adaptables = Resource.class)
public class MyModel {
    private String title;
    
    public String getTitle() {
        return title;
    }
    
    public void setTitle(String title) {
        this.title = title;
    }
}
```

**Note**: If thread safety is actually required (e.g., OSGi service with mutable state), use `AtomicReference` or proper synchronization at the method body level, not the entire getter/setter.

---

## Exception Handling

### java:S1181 — Throwable and Error should not be caught
**Severity**: MAJOR
**Type**: Code Smell

#### Example
```java
// ❌ MAJOR issue (catching Throwable masks serious errors)
try {
    doWork();
} catch (Throwable t) {
    log.error("Error", t);
}
```

**Remediation**:
```java
// ✅ Fixed (catch specific exceptions)
try {
    doWork();
} catch (IOException | RepositoryException e) {
    log.error("Error during work", e);
}
```

---

### java:S1166 — Exception handlers should preserve the original exceptions
**Severity**: MAJOR
**Type**: Code Smell

#### Example
```java
// ❌ MAJOR issue (original exception lost)
try {
    resolver.commit();
} catch (PersistenceException e) {
    throw new RuntimeException("Commit failed");
}
```

**Remediation**:
```java
// ✅ Fixed (preserve original exception)
try {
    resolver.commit();
} catch (PersistenceException e) {
    throw new RuntimeException("Commit failed", e);
}
```

---

## Code Duplication

### java:S1192 — String literals should not be duplicated
**Severity**: MINOR
**Type**: Code Smell

#### AEM-Specific Example
```java
// ❌ MINOR issue (repeated string literals)
String title = props.get("jcr:title", String.class);
String desc = props.get("jcr:description", String.class);
log.info("Title: {}", title);
log.info("Description: {}", desc);
```

**Remediation**:
```java
// ✅ Fixed (extract constants)
private static final String PROP_TITLE = "jcr:title";
private static final String PROP_DESCRIPTION = "jcr:description";

String title = props.get(PROP_TITLE, String.class);
String desc = props.get(PROP_DESCRIPTION, String.class);
log.info("Title: {}", title);
log.info("Description: {}", desc);
```

---

## OSGi Service Best Practices

### java:S3066 — "enum" fields should not be publicly mutable
**Severity**: MAJOR
**Type**: Bug

#### AEM-Specific Example
```java
// ❌ MAJOR issue (mutable enum field)
@Component(service = MyService.class)
public class MyServiceImpl implements MyService {
    public enum Mode { EDIT, PREVIEW }
    public Mode currentMode = Mode.EDIT; // Mutable public field
}
```

**Remediation**:
```java
// ✅ Fixed (private field with getter/setter)
@Component(service = MyService.class)
public class MyServiceImpl implements MyService {
    public enum Mode { EDIT, PREVIEW }
    private Mode currentMode = Mode.EDIT;
    
    public Mode getCurrentMode() {
        return currentMode;
    }
    
    public void setCurrentMode(Mode mode) {
        this.currentMode = mode;
    }
}
```

---

## Performance Issues

### java:S1943 — Classes and methods that rely on the default system encoding should not be used
**Severity**: MAJOR
**Type**: Bug

#### Example
```java
// ❌ MAJOR issue (platform-dependent encoding)
String content = new String(bytes);
```

**Remediation**:
```java
// ✅ Fixed (explicit UTF-8 encoding)
import java.nio.charset.StandardCharsets;

String content = new String(bytes, StandardCharsets.UTF_8);
```

---

### java:S1854 — Unused assignments should be removed
**Severity**: MAJOR
**Type**: Code Smell

#### Example
```java
// ❌ MAJOR issue (unused variable assignment)
String path = "/content/mysite";
path = resource.getPath(); // Previous assignment wasted
log.info("Path: {}", path);
```

**Remediation**:
```java
// ✅ Fixed (remove unused assignment)
String path = resource.getPath();
log.info("Path: {}", path);
```

---

## Remediation Workflow

For each SonarQube issue:

1. **Locate the exact file and line number** — use the CSV's `Project File Location` and `Line Number` fields
2. **Read the surrounding code context** — understand why the pattern was flagged
3. **Apply the AEM-specific remediation pattern** — use the examples above as templates
4. **Verify the fix compiles** — run `mvn clean install` locally
5. **Test the change** — ensure functionality is preserved
6. **Re-run the Cloud Manager pipeline** — confirm the issue is resolved

## Additional Resources

- [SonarQube Java Rules](https://rules.sonarsource.com/java/)
- [AEM Code Quality Guidelines](https://experienceleague.adobe.com/docs/experience-manager-65/developing/introduction/dev-guidelines-bestpractices.html)
- [AEM as a Cloud Service Best Practices](https://experienceleague.adobe.com/docs/experience-manager-cloud-service/content/implementing/developing/development-guidelines.html)
