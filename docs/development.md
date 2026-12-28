# Development Guide

This document covers development setup and practices for the **EnduranceTrio Tracker** project. For
an overview of the project, see the [main README.md](../README.md).

## Table of Contents

1. [Technology Stack](#technology-stack)
2. [API Key Management](#api-key-management)
3. [Database](#database)
4. [Installation](#installation)
5. [Code & Naming Conventions](#code--naming-conventions)
6. [Testing](#testing)
7. [Programmatic Version Management](#programmatic-version-management)
8. [SonarQube Cloud Configuration](#sonarqube-cloud-configuration)
9. [Security Scanning](#security-scanning)

## Technology Stack

- **Java 25** - Latest LTS version for optimal performance and features
- **Spring Boot 4.2.0** - Modern application framework with latest stable features
- **Spring Data JPA** - Robust data persistence and repository abstraction
- **PostgreSQL 18** - An advanced Open Source Relational Database for data persistence
- **H2 Database** - In-memory database for testing
- **Flyway** - Database migration and version control
- **Spring Security** - API key authentication and security configuration
- **SpringDoc OpenAPI** - Automated Swagger/OpenAPI documentation generation
- **Maven 3.10.2** - Dependency management and build automation (pinned by the Maven wrapper)

## API Key Management

### Overview

The **EnduranceTrio Tracker** REST API uses secure API key authentication. All API keys are stored
as bcrypt hashes in the database for enhanced security. This section explains how to generate secure
API keys, create their bcrypt hashes, and store them in the database.

### Generate Secure API keys

Generate cryptographically secure random API keys, with `openssl`, executing the following command:

```shell
openssl rand -base64 32
```

The above command generates a 32-character secure API key. A 48-character secure API key (even more
secure), can be generated executing the following command:

```shell
openssl rand -base64 48
```

### Generate bcrypt Hashes

Using **Python3** is the recommended method to generate bcrypt hashes. On Ubuntu/Debian, ensure
the bcrypt library is installed with the following command:

```shell
sudo apt update && sudo apt install python3-bcrypt
```

Then, replace the placeholder in the below command as appropriate and execute it to generate
the bcrypt hash from the previously generated API key.

```shell
python3 -c "import bcrypt; print(bcrypt.hashpw('{API_KEY}'.encode('utf-8'), bcrypt.gensalt(rounds=12)).decode('utf-8'))"
```

> **Placeholder Definition**
>
> + **{API_KEY}** : The API key

### Initialize First Account via Environment Variables

The application supports automatic initialization of the first tracker account using environment
variables. This is the recommended approach for initial setup.

The service responsible for initializing the first tracker account will be executed upon application
first startup. This service checks for the presence of environment variables `FIRST_OWNER` and
`FIRST_HASH` during application startup. If both variables are provided and valid, it creates
the initial tracker account in the database. If an account with the provided owner name already
exists in the database, its key hash will be overridden with the provided key hash.

### Complete Workflow

```shell
# 1. Generate a secure API key
API_KEY=$(openssl rand -base64 32)
echo "Generated API Key: ${API_KEY}"

# 2. Set environment variables and start application
export FIRST_OWNER="system"
export FIRST_HASH=$(python3 -c "import bcrypt; print(bcrypt.hashpw('${API_KEY}'.encode('utf-8'), bcrypt.gensalt(rounds=12)).decode('utf-8'))")

# 3. Check if the environment variables are correct
echo "First Owner: ${FIRST_OWNER}"
echo "First Hash: ${FIRST_HASH}"

# IMPORTANT: Store the raw API key securely - you won't be able to retrieve it later!
# Only the bcrypt hash should be stored in the database.
```

### Store Hashes in the Database

Access the database console, replace the placeholders in the below SQL command as appropriate and
execute it to insert the new account into the `tracker_account` table (see the
[database section](#database)).

```sql
INSERT INTO tracker_account (owner, account_key, enabled, version, created_at)
    VALUES ('{OWNER}', '{API_KEY_HASH}', TRUE, 0, CURRENT_TIMESTAMP);
```

> **Placeholder Definition**
>
> + **{OWNER}** : The name of the owner/user of the API key
> + **{API_KEY_HASH}** : The bcrypt hash of the API key (not the raw API key)

### Security Best Practices

1. Key Generation
    - Use cryptographically secure random generators
    - Minimum 32 characters length
    - Base64 encoding for URL-safe characters
2. Hash Storage
    - Always use bcrypt with cost factor 12
    - Never store raw API keys in the database
    - Include account name and creation timestamp
3. Operational Security
    - Securely transmit the raw API key to the end user once
    - Implement key rotation policies
    - Monitor and audit API key usage
    - Store the raw key securely during initial distribution
    - When the application initial startup is completed, unset the environment variables
      `FIRST_OWNER` and `FIRST_HASH`.

### Verification

You can verify API keys work by testing with the provided endpoints using the
`Authorization: Bearer api-key-here` and `ET-Owner: account-name-here` headers as shown
in the [API Endpoints](../README.md#api-endpoints) section of the [main README.md](../README.md).

## Database

The application uses a [PostgreSQL](https://www.postgresql.org/) database and an *H2 in-memory
database*, configured with PostgreSQL compatibility mode for testing purposes.

All database schema changes are managed with [Flyway](https://github.com/flyway/flyway). Migration
scripts are located in the `endurancetrio-data/src/main/resources/db/migration` folder and are
automatically executed on application startup. Migrations support both H2 (test)
and PostgreSQL (development and production).

The file [`DATABASE.md`](../endurancetrio-data/src/main/resources/db/DATABASE.md) documents the
development and management of the application's database.

### Database, Schema, and Application User Setup

Login into the [PostgreSQL](https://www.postgresql.org/) server, replace the placeholders in the
commands below as appropriate, and execute them
to [create](https://www.postgresql.org/docs/current/sql-createdatabase.html) the database
for the **EnduranceTrio Tracker** REST API:

```shell
sudo -u postgres psql
```

```sql
CREATE DATABASE {DATABASE_NAME} ENCODING 'UTF8' LOCALE_PROVIDER icu ICU_LOCALE 'und' TEMPLATE template0;
```

> **Placeholder Definition**
>
> + **{DATABASE_NAME}** : The name chosen for the new database;

Confirm that the database was created, then connect to it:

```sql
\l
\c {DATABASE_NAME}
```

Create the schema for the **EnduranceTrio Tracker** REST API:

```sql
CREATE SCHEMA IF NOT EXISTS {SCHEMA_NAME};
```

> **Placeholder Definition**
>
> + **{SCHEMA_NAME}** : The name chosen for the new schema;

Confirm the schema creation:

```sql
\dn
```

[Create a user](https://www.postgresql.org/docs/current/sql-createuser.html) for the
**EnduranceTrio Tracker** database/schema management:

```sql
CREATE USER {USERNAME} WITH PASSWORD '{PASSWORD}';
```

> **Placeholder Definition**
>
> + **{USERNAME}** : The new account name in the PostgreSQL Server;
> + **{PASSWORD}** : The password of the new account in the PostgreSQL Server.

Confirm that the user creation:

```sql
\du
```

[Grant](https://www.postgresql.org/docs/current/sql-grant.html) the necessary permissions to the
**EnduranceTrio Tracker** schema user:

```sql
GRANT CONNECT ON DATABASE {DATABASE_NAME} TO {USERNAME};
GRANT USAGE ON SCHEMA {SCHEMA_NAME} TO {USERNAME};
GRANT CREATE ON SCHEMA {SCHEMA_NAME} TO {USERNAME};
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA {SCHEMA_NAME} TO {USERNAME};
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA {SCHEMA_NAME} TO {USERNAME};
ALTER DEFAULT PRIVILEGES IN SCHEMA {SCHEMA_NAME} GRANT ALL PRIVILEGES ON TABLES TO {USERNAME};
ALTER DEFAULT PRIVILEGES IN SCHEMA {SCHEMA_NAME} GRANT ALL PRIVILEGES ON SEQUENCES TO {USERNAME};
```

> **Placeholder Definition**
>
> + **{DATABASE_NAME}** : The name chosen for the new database;
> + **{SCHEMA_NAME}** : The name chosen for the new schema;
> + **{USERNAME}** : The account name in the PostgreSQL Server to whom the privileges will be assigned.

Confirm that the privileges were granted:

```sql
\l
```

Once all the commands were executes, exit the PostgreSQL server:

```sql
\q
```

### Troubleshooting

**Connection refused**: Ensure PostgreSQL is running:

```bash
sudo systemctl status postgresql
```

**Permission denied**: Verify user has proper grants:

```sql
SELECT * FROM information_schema.role_table_grants  WHERE grantee = '{USERNAME}';
```

## Installation

### 1. Prerequisites

- [Java 25](https://javaalmanac.io/jdk/25/) or higher
- [Apache Maven](https://maven.apache.org/)
- [PostgreSQL](https://www.postgresql.org/)

### 2. Clone the repository

```shell
git clone git@github.com:EnduranceCode/endurancetrio-tracker.git
cd endurancetrio-tracker
```

#### 3. Configure application secrets

Create the `application-secrets.yaml` configuration file from the provided
[template](../endurancetrio-app/src/main/resources/template-secrets.yaml), with the following
command:

```shell
cp endurancetrio-app/src/main/resources/template-secrets.yaml endurancetrio-app/src/main/resources/application-secrets.yaml
```

Now, edit the `application-secrets.yaml` file:

- **Set database credentials**: replace `{USER}` and `{PASSWORD}` with your desired values.

> **Security Notice**
>
> Never commit the application-secrets.yaml file, or any file containing credentials, to version
> control.
> Ensure that your `.gitignore` rules prevent accidental commits of sensitive configuration.

### 4. Build the project

From the repository root, run the following command to compile the application and install
its dependencies:

```shell
./mvnw clean install
```

The Maven version is pinned by `.mvn/wrapper/maven-wrapper.properties` and is currently **3.10.2**.
Maven 3.10 moved to Maven Resolver 2.x, aligning dependency resolution with Maven 4, so this pin is
kept in step with the Java and Spring Boot versions. Under Resolver 2 you may see two harmless
`Could not transfer metadata /.meta/prefixes.txt ... HTTP Status: 401` warnings from repositories
declared in Flyway's transitive POMs. They are an upstream prefix-file discovery issue
([apache/maven#13050](https://github.com/apache/maven/issues/13050)) and do not affect resolution.

### 5. Run the application

The application uses Spring Boot profiles for environment-specific configuration:

- `application-local.yaml` – Active during local development.
- `application-dev.yaml` – For development environments.
- `application-prod.yaml` – For production environments.

You can manually activate a profile when running the application with `spring-boot:run`:

```shell
-Dspring-boot.run.profiles=local
```

Or, for standard JAR execution:

```shell
-Dspring.profiles.active=dev
```

A helper script, `launch-app.sh`, is provided to streamline local development. It uses
`spring-boot:run` to compile and start the application directly with the **local** profile
enabled, skipping the separate packaging step for faster iteration:

```shell
./launch-app.sh
```

This project also includes an IntelliJ run configuration stored in the `.run/` folder. After opening
the project in [IntelliJ](https://www.jetbrains.com/idea/), you will find a `TrackerApplication`
entry in the *run/debug* configuration dropdown. Select it and run the application with
`Shift + F10`, or use `Shift + F9` to run the application in debug mode.

The run configuration uses the `local` Spring profile (`application-local.yaml`), so you can start
developing immediately without additional setup.

## Code & Naming Conventions

### Data Transfer Objects (DTOs)

Every type declared in a `*.dto` package carries the `DTO` suffix. This is a hard rule and applies
to records, interfaces and enums alike, not just to the outer wrapper object.

- Name DTOs after their role, for example `RouteDTO`, `RouteMetricsDTO` and `ErrorDTO`.
- When the natural name is already taken by an outer wrapper, choose a distinct name for the inner
  type rather than dropping the suffix.
- The types in the `dto.geojson` package are the exception: they keep the names of the GeoJSON
  object model they mirror (`Feature`, `Geometry`, `PointGeometry`, `LineStringGeometry`,
  `RouteProperty` and `RouteSegmentProperty`).

### Controllers, Services and Repositories

This section establishes naming guidelines for controllers, services and repositories, based on clarity,
maintainability, and semantic meaning.

#### General Principles

- **Interfaces define contracts**; implementations should have meaningful names.
- Use suffixes that reflect the role or nature of the implementation (e.g., `Main`, `Cached`, `Remote`).
- Avoid generic suffixes like `Impl` unless absolutely necessary.
- Keep naming consistent across layers.

#### Controllers

##### REST Controllers

- **Interface**:
    - Purpose: Hold OpenAPI annotations and define endpoint contracts.
    - Naming: `DomainAPI` (e.g., `UserAPI`).
- **Implementation**:
    - Annotate with `@EnduranceTrioRestController`.
    - Naming: `DomainRestController` (e.g., `UserRestController`).

```java
public interface UserAPI {
  /* OpenAPI annotations */
}

@EnduranceTrioRestController
public class UserRestController implements UserAPI {
  /* endpoints */
}
```

##### Web Controllers

- **Interface**: Optional (usually not needed unless for documentation or testing).
    - Naming: `DomainWeb` (e.g., `UserWeb`).
- **Implementation**:
    - Annotate with `@Controller`.
    - Naming: `EntityWebController` (e.g., `UserWebController`).

```java
@Controller
public class UserWebController {
  /* Thymeleaf views */
}
```

##### Web Layer Endpoint Method Ordering

To make a controller easy to navigate, endpoint methods must use one deterministic route order.
This rule applies to REST controllers and does not depend on the order in which springdoc renders
the OpenAPI page.

- **Route sequence**: order methods by request path, with the root path first, static path segments
  before parameterized segments, and shorter paths before their descendants.
    - *Example*: `GET /users` appears before `GET /users/{id}`.
    - *Example*: `/users/active` appears before `/users/{id}`.
- **HTTP verb sequence**: when multiple methods use the same path, order them `GET`, `POST`, `PUT`,
  `PATCH`, `DELETE`.
- **Grouping**: keep related endpoint methods together; do not scatter methods for the same route
  across the class.
- **Helpers**: place private helper methods after all endpoint methods and order them
  alphabetically.
- **Documentation**: keep each mapping annotation and its Javadoc directly attached to the method it
  documents when moving methods.

#### Service Layer

- **Interface**:
    - Naming: `DomainService` (e.g., `UserService`).
- **Implementation**:
    - Annotate with `@Service`.
    - Naming:
        - If single implementation: `DomainServiceMain` (e.g., `UserServiceMain`).
        - If multiple implementations: Use descriptive suffixes (e.g., `UserServiceCached`, `UserServiceRemote`).

```java
public interface UserService {
  /* business logic */
}

@Service
public class UserServiceMain implements UserService {
  /* implementation */
}
```

> **Why not `Impl`?**
> `Impl` is semantically weak. Descriptive suffixes improve readability and convey purpose.

##### Service Layer Method Ordering (CRUD Standard)

To promote maintainability, facilitate quick navigation through business logic as well as to impose
semantic structure and align methods with the entity lifecycle, the methods within the Service
implementation must be ordered based on their primary **CRUD** operation (Create, Read, Update,
Delete).

- **Primary Grouping**: Methods must first be grouped by the **Domain Entity** they primarily
operate on.
- **Secondary Ordering (Within Group)**: Within each entity group, methods must be strictly ordered
by the CRUD operation they perform:
    1.  **CREATE** Operations (e.g., `createUser`, `addAddress`)
    2.  **READ** Operations (e.g., `findById`, `findAllActive`, `existsByUsername`)
    3.  **UPDATE** Operations (e.g., `updateStatus`, `modifyPassword`)
    4.  **DELETE** Operations (e.g., `deleteById`, `removeAllInactive`)
    5.  **UTILITY/AD-HOC** Operations (Any business logic that does not fit CRUD, placed at the end).

- **Tertiary Ordering (Within CRUD Group)**: If multiple methods fall into the same CRUD category
(e.g., multiple **READ** methods), they must be ordered **alphabetically by their method name**.

- **Example (User Entity)**:
    1.  `addRole(Long userId, Role role)` (CREATE)
    2.  `create(User user)` (CREATE)
    3.  `findAllActive()` (READ)
    4.  `findById(Long id)` (READ)
    5.  `updateEmail(Long id, String newEmail)` (UPDATE)
    6.  `deleteById(Long id)` (DELETE)
    7.  `sendPasswordResetEmail(String email)` (UTILITY)

> **Rationale**: This order helps developers quickly locate methods based on what they *do*
> to the entity, providing a clear map of the entity's data lifecycle within the application.

##### Private Method Ordering

Private methods, which support the public contract, must follow a consistent placement
and ordering standard to improve internal code readability.

1.  **Placement**: All private methods must be placed **after** all public methods of the class.
2.  **Ordering**: Private methods must be ordered **alphabetically by their method name**. This
provides the simplest and most predictable structure for implementation details.

##### Private Inner Types

Private inner types (classes, records, enums and interfaces) that support the enclosing class
must follow a consistent placement and ordering standard:

1. **Placement**: All private inner types must be placed **after** all methods of the enclosing
   class (public and private).
2. **Ordering**: Private inner types must be ordered **alphabetically by their type name**.
3. **Javadoc**: Each private inner type must carry a Javadoc block describing its purpose.

#### Repository Layer

- Prefer Spring Data JPA interfaces:

```java
@Repository
public interface UserRepository extends JpaRepository<User, Long> {}
```

##### Repository Layer Method Ordering

For Repository interfaces extending Spring Data JPA base classes (e.g., `JpaRepository`),
a comprehensive method ordering rule is not strictly necessary, as the core CRUD contract
is inherited.

- **Inherited Methods**: The inherited methods (`save`, `findById`, `findAll`, `deleteById`, etc.)
are implicitly defined first.
- **Custom Methods**: Any custom query methods (defined by name or with `@Query`) must be strictly
  ordered by the CRUD operation they perform. If multiple methods fall into the same CRUD category
  (e.g., multiple **READ** methods), they must be ordered **alphabetically by their method name**.

```java
@Repository
public interface UserRepository extends JpaRepository<User, Long> {

  // Custom query methods must be in alphabetical order:

  boolean existsByUsername(String username);

  List<User> findAllByStatus(UserStatus status);

  Optional<User> findByEmail(String email);
}
```

### Entity Layer

This section documents how JPA entities should be created and managed in the `endurancetrio-data`
module.

#### Package Structure

Each domain group follows a consistent package layout under
`com.endurancetrio.data.{domain}.model`:

```
{domain}/
  model/
    converter/          → JPA AttributeConverter implementations
    entity/             → JPA entity classes
    enumerator/         → Code-backed enums stored as VARCHAR columns
```

#### Base Classes

Two base class options are available, chosen based on the primary key strategy:

**1. `BaseEntity<Long>`** — for entities with a surrogate, sequence-generated `id`:

- **`id`** — auto-generated primary key via `GenerationType.SEQUENCE`
- **`version`** — optimistic locking field (`@Version`)
- **`createdAt` / `updatedAt`** — auditing timestamps via `@CreatedDate` / `@LastModifiedDate`
- **`equals()` / `hashCode()`** — ID-based equality (same class + same non-null ID)

```java
public class MyEntity extends BaseEntity<Long> { ... }
```

Only entities that need a non-`Long` ID type should extend `BaseEntity` with a different type
parameter; currently all entities use `Long`.

**2. `AuditableEntity`** — for entities with a natural (business) primary key that is assigned
rather than generated:

- **`version`** — optimistic locking field (`@Version`)
- **`createdAt` / `updatedAt`** — auditing timestamps via `@CreatedDate` / `@LastModifiedDate`
- **No auto-generated ID** — the entity defines its own `@Id` on a natural key field

```java
public class MyEntity extends AuditableEntity { ... }
```

#### Entity Declaration

```java

@Entity(name = "MyEntity")
@Table(name = "my_entity")
@SequenceGenerator(
    name = "seq_endurancetrio_generator",
    sequenceName = "seq_my_entity_id",
    allocationSize = 1
)
public class MyEntity extends BaseEntity<Long> {

  @Serial
  private static final long serialVersionUID = 1L;
```

- `@Entity(name = "...")` must use the simple PascalCase class name.
- `@Table(name = "...")` must use snake_case, plural table names matching the database schema.
- `@SequenceGenerator` must use the shared generator name `seq_endurancetrio_generator` and a
  sequence name following the pattern `seq_{table}_id`.
- Every entity must declare `@Serial private static final long serialVersionUID = 1L`.

#### Natural Key Entities

Entities with a natural (business) primary key extend `AuditableEntity` directly rather than
`BaseEntity<Long>`. This pattern is used when the primary key is assigned in application code and
has business meaning (e.g., `TrackerAccount` keyed by `owner`).

```java
@Entity
@Table(name = "my_natural_entity")
public class MyNaturalEntity extends AuditableEntity {

  @Id
  @Column(name = "natural_key", nullable = false, unique = true, length = 50)
  private String naturalKey;
```

- `@Entity` does **not** require a `name` attribute; the class name is used by default.
- No `@SequenceGenerator` is declared — the identifier is assigned, not generated.
- The `@Id` field is the natural key and must be annotated with `@Column(unique = true)`.
- `equals()` and `hashCode()` are based on the natural key field(s), not delegated to `super`.
- Use `@Column(length = ...)` to constrain the natural key column size.

#### Javadoc Convention

Every entity must have a class-level Javadoc block describing what the entity represents, followed
by a `<ul>` documenting each field with a link to its getter:

```java
/**
 * The {@link MyEntity} entity represents ...
 * <p>
 * The {@link MyEntity}'s fields are defined as follows:
 * <ul>
 *   <li>
 *     {@link #getId() id} : the unique identifier ...
 *   </li>
 *   <li>
 *     {@link #getFieldName() fieldName} : the description ...
 *   </li>
 * </ul>
 */
```

#### Constructor

Always provide a public no-argument constructor that calls `super()`. Initialize collection fields
to `new HashSet<>()` in the constructor:

```java
public MyEntity() {
  super();
  this.children = new HashSet<>();
}
```

#### Field & Column Naming

- Fields follow camelCase in Java.
- `@Column(name = "...")` uses snake_case matching the database column.
- Nullable columns omit `nullable`; required columns use `nullable = false`.
- Boolean fields use the `is` prefix for the field name (e.g., `isActive`) and `get`/`set` prefix
  for accessors (e.g., `getActive()`, `setActive()`).
- Enum fields are annotated with `@Convert(converter = XxxConverter.class)` and stored as VARCHAR
  codes, never as ORDINAL.
- Validation annotations (`@Pattern`, `@AssertTrue`) are placed on the field directly.

```java

@Column(name = "full_name", nullable = false)
private String fullName;

@Column(name = "is_active", nullable = false)
private Boolean isActive;

@Column(name = "race_type", nullable = false)
@Convert(converter = RaceTypeConverter.class)
private RaceType raceType;
```

#### Associations

All associations use `FetchType.LAZY`. Use `Set<>` (not `List`) for collection fields:

| Annotation    | Cascade                  | Example                                                         |
|---------------|--------------------------|-----------------------------------------------------------------|
| `@ManyToOne`  | None                     | `@ManyToOne(fetch = FetchType.LAZY)`                            |
| `@OneToOne`   | `ALL` + `orphanRemoval`  | `@OneToOne(fetch = LAZY, cascade = ALL, orphanRemoval = true)`  |
| `@OneToMany`  | `ALL` + `orphanRemoval`  | `@OneToMany(fetch = LAZY, cascade = ALL, orphanRemoval = true)` |
| `@ManyToMany` | `PERSIST, MERGE` or none | `@ManyToMany(fetch = FetchType.LAZY)`                           |

- `@OneToMany` with `@JoinColumn` (foreign key on child table) is preferred over `mappedBy` when the
  child has no inverse reference.
- `@ManyToMany` always uses a `@JoinTable` with explicit join column names.

#### Bidirectional Helper Methods

When both sides of a relationship exist, provide `addXxx` / `removeXxx` helper methods that maintain
consistency on both sides:

```java
public void addChild(Child child) {
  if (child != null && this.children.add(child)) {
    child.setParent(this);
  }
}

public void removeChild(Child child) {
  if (child != null && this.children.remove(child)) {
    child.setParent(null);
  }
}
```

#### Method Ordering

Methods in an entity class follow this order:

1. Javadoc + class declaration
2. `@Serial` / `serialVersionUID`
3. Fields (simple columns first, associations last)
4. Constructor(s)
5. `@AssertTrue` validation methods
6. Bidirectional helper methods (`addXxx` / `removeXxx`)
7. Getters and setters (alphabetically by field name)
8. `equals(Object)` → delegates to `super.equals(o)` (or natural key check for `AuditableEntity` entities)
9. `hashCode()` → delegates to `super.hashCode()` (or natural key hash for `AuditableEntity` entities)
10. `toString()` → uses `StringJoiner`

#### equals(), hashCode() and toString()

- **Surrogate key entities** (extending `BaseEntity`): `equals()` and `hashCode()` must delegate to
  `super` (the `BaseEntity` ID-based contract):

```java
@Override
public boolean equals(Object o) {
  return super.equals(o);
}

@Override
public int hashCode() {
  return super.hashCode();
}
```

- **Natural key entities** (extending `AuditableEntity` directly): `equals()` and `hashCode()` must
  be implemented based on the natural key field(s):

```java
@Override
public boolean equals(Object o) {
  if (this == o) {
    return true;
  }

  if (!(o instanceof NaturalKeyEntity that)) {
    return false;
  }

  Class<?> thisClass = org.hibernate.Hibernate.getClass(this);
  Class<?> thatClass = org.hibernate.Hibernate.getClass(that);

  if (thisClass != thatClass) {
    return false;
  }

  return naturalKey != null && naturalKey.equals(that.getNaturalKey());
}

@Override
public int hashCode() {
  return Objects.hash(naturalKey);
}
```

- `toString()` must use `StringJoiner` with the pattern
  `EntityName.class.getSimpleName() + "[", "]"`. Include all scalar fields and, for associations,
  only the referenced entity's ID (using
  `Optional.ofNullable(...).map(X::getId).orElse(null)`):

```java

@Override
public String toString() {
  return new StringJoiner(", ", MyEntity.class.getSimpleName() + "[", "]")
      .add("id=" + this.getId())
      .add("name='" + name + "'")
      .add("parentId=" + Optional.ofNullable(parent).map(Parent::getId).orElse(null))
      .toString();
}
```

#### Enums

All persisted enums must use a code-based pattern with a dedicated JPA `AttributeConverter`:

```java
public enum MyEnum {
  VALUE_A("VALUE_A"),
  VALUE_B("VALUE_B");

  private final String code;

  MyEnum(String code) {
    this.code = code;
  }

  public String getCode() {
    return code;
  }

  @Override
  public String toString() {
    return code;
  }
}
```

**Converter:**

```java

@Converter
public class MyEnumConverter implements AttributeConverter<MyEnum, String> {

  @Override
  public String convertToDatabaseColumn(MyEnum value) {
    return Optional.ofNullable(value).map(MyEnum::getCode).orElse(null);
  }

  @Override
  public MyEnum convertToEntityAttribute(String code) {
    return Stream.of(MyEnum.values())
        .filter(e -> e.getCode().equals(code))
        .findFirst()
        .orElseThrow(() -> new IllegalArgumentException(
            "The value '" + code + "' returned from the database is not a valid MyEnum code"));
  }
}
```

- Enums live in `{domain}.model.enumerator`.
- Converters live in `{domain}.model.converter`.
- Never use `EnumType.ORDINAL` or `EnumType.STRING` — always go through a converter.

#### Inheritance

Use `@Inheritance(strategy = InheritanceType.JOINED)` when entities share a common base table:

```java

@Entity(name = "Race")
@Table(name = "race")
@Inheritance(strategy = InheritanceType.JOINED)
public class Race extends BaseEntity<Long> { ...
}
```

### Configuration File Key Ordering

All `application-*.yaml` and `*.properties` files must follow a consistent key ordering convention
to reduce merge conflicts and make key locations predictable.

#### Rules

1. **Root-level keys**: ordered alphabetically.
2. **Nested keys**: ordered alphabetically within each section.
3. **Exception — `username`/`password` pairs**: kept as a logical credentials pair, with `username`
   before `password`, regardless of alphabetical order.
4. **`.properties` files**: follow the same alphabetical ordering rule.

#### Example (`application-test.yaml`)

```yaml
logging:
  level:
    org.hibernate.SQL: debug
    org.hibernate.orm.jdbc.bind: trace

spring:
  datasource:
    password: test
    url: jdbc:h2:mem:endurancetrio_tracker;MODE=PostgreSQL;DATABASE_TO_LOWER=TRUE;COLLATION=und
    username: sa
```

> `username` appears before the alphabetically-earlier `password` because they form a credentials
> pair.

## Testing

This section documents the testing standards, conventions, and practices for the project. All tests
must comply with these rules.

### Testing Approach

All tests are **pure unit tests** — fast, isolated, and requiring no Spring context. There are three
categories:

| Category                  | Description                                                            | Framework                    |
|---------------------------|------------------------------------------------------------------------|------------------------------|
| **Plain POJO tests**      | Entities, DTOs, responses — verify constructors, accessors, `toString` | JUnit 5 only                 |
| **Mockito-based tests**   | Services, mappers — mock dependencies to isolate the class under test  | JUnit 5 + Mockito            |
| **Bean Validation tests** | Custom validation annotations — programmatic `Validator` setup         | JUnit 5 + Jakarta Validation |

No test currently loads a Spring application context (`@SpringBootTest`, `@DataJpaTest`,
`@WebMvcTest`, etc.). If integration tests are added in the future, they must use the existing
[test configuration](#test-configuration).

### Test Frameworks & Dependencies

| Dependency                            | Scope                            | Used In Module           |
|---------------------------------------|----------------------------------|--------------------------|
| **JUnit 5** (Jupiter)                 | Inherited via Spring Boot parent | All modules              |
| **Mockito**                           | Inherited via Spring Boot parent | `endurancetrio-business` |
| `spring-boot-starter-data-jpa-test`   | Test                             | `endurancetrio-data`     |
| `spring-boot-starter-flyway-test`     | Test                             | `endurancetrio-data`     |
| `com.h2database:h2`                   | Test                             | `endurancetrio-data`     |
| `spring-boot-starter-validation-test` | Test                             | `endurancetrio-business` |
| `spring-boot-starter-actuator-test`   | Test                             | `endurancetrio-app`      |
| `spring-boot-starter-webmvc-test`     | Test                             | `endurancetrio-app`      |
| `spring-boot-starter-security-test`   | Test                             | `endurancetrio-app`      |

Module-specific test starters are declared **per module** based on what that module needs to test.
JUnit 5 and Mockito are inherited from the Spring Boot parent POM via `spring-boot-starter-test`.

### Test Class Naming

All test classes must follow the pattern:

```
{ClassUnderTest}Test.java
```

| Test Class                   | Tests Class              |
|------------------------------|--------------------------|
| `TrackerAccountTest`         | `TrackerAccount`         |
| `RouteServiceMainTest`       | `RouteServiceMain`       |
| `DeviceTelemetryMapperTest`  | `DeviceTelemetryMapper`  |
| `RouteSegmentsValidatorTest` | `RouteSegmentsValidator` |

Service implementations use the `Main` suffix (not `Impl`), so their tests follow the same naming
(e.g., `RouteServiceMain` → `RouteServiceMainTest`).

### Test Class Declaration

- Class must be **package-private** (no `public` modifier).
- No class-level annotation for plain POJO tests.
- `@ExtendWith(MockitoExtension.class)` must be present on Mockito-based tests.
- Bean Validation tests use a programmatic `Validator` bootstrap in `@BeforeEach` (no Mockito
  extension required).

```java
// Plain POJO test — no annotation
class TrackerAccountTest { ...
}

// Mockito test — single annotation
@ExtendWith(MockitoExtension.class)
class RouteServiceMainTest { ...
}

// Bean Validation test — programmatic Validator, no Mockito
class RouteSegmentsValidatorTest { ...
}
```

### Test Structure

#### Field Conventions

- **Constants**: `private static final` fields at the top of the class.
- **Test fixture objects**: declared as `private` instance fields.
- **Mock dependencies**: annotated with `@Mock`.
- **Class under test**: annotated with `@InjectMocks`, field named `underTest`.

```java
private static final String OWNER = "system";
private static final Long DEVICE_ID = 12345L;

@Mock
private RouteMapper routeMapper;

@Mock
private RouteRepository routeRepository;

@InjectMocks
private RouteServiceMain underTest;
```

#### Setup Method

A single `@BeforeEach void setUp()` method must create all test fixtures:

```java
@BeforeEach
void setUp() {
    testAccount = new TrackerAccount(OWNER, KEY, true);
    var device = new DeviceTelemetry();
    device.setId(DEVICE_ID);
    existingDevices = Set.of(device);
}
```

#### Test Method Naming

Test methods use `camelCase` describing the scenario:

| Pattern           | Examples                                                                               |
|-------------------|----------------------------------------------------------------------------------------|
| POJO/Record tests | `dtoShouldRetainValues`, `entityShouldRetainValues`                                    |
| Happy path        | `create`, `update`, `findAll`, `findById`, `save`, `validateKey`                       |
| Error/edge case   | `createWithIdShouldThrow`, `updateWithNonExistingRoute`, `validateKeyWithUnknownOwner` |
| Empty data        | `findAllWhenNoRoutesExist`, `findMostRecentRecordForEachDeviceWithEmptyData`           |
| Null safety       | `mapNullDTO`, `mapNullEntity`, `updateEntityWithNullDTO`                               |
| Validation        | `isValid`, `isValidWithInvalidFirstOrder`                                              |

### Mocking Standards

#### Annotations

- `@Mock` for all dependencies.
- `@InjectMocks` for the class under test.

```java

@Mock
private RouteMapper routeMapper;

@Mock
private RouteRepository routeRepository;

@InjectMocks
private RouteServiceMain underTest;
```

#### Stubbing Patterns

| Scenario              | Pattern                                                  |
|-----------------------|----------------------------------------------------------|
| Return value          | `when(mock.method(...)).thenReturn(value)`               |
| Return based on input | `when(mock.method(...)).thenAnswer(invocation -> ...)`   |
| Void method           | `doAnswer(invocation -> { ... }).when(mock).method(...)` |
| Argument matchers     | `any()`, `anySet()`, `any(RouteDTO.class)`               |
| Custom matching       | `argThat(arg -> condition)`                              |

#### Verification

```java
verify(repository, times(1)).

save(entity);

verify(mapper, never()).

map(any());
```

#### Private Field Injection

Use `ReflectionTestUtils.setField()` only when the class under test has `@Value`-injected fields
that would normally be set by Spring:

```java
ReflectionTestUtils.setField(underTest, "firstOwner",OWNER);
```

### Assertion Style

The project's tests currently use `org.junit.jupiter.api.Assertions.*` static imports for all
assertions. JUnit 5 assertions (`assertEquals`, `assertNotNull`, `assertThrows`, etc.) remain the
default and are preferred for consistency with existing test classes.

Other assertion libraries may be used in new tests at the developer's discretion. Notable options:

- **AssertJ** — fluent API with better diagnostics (e.g., `usingRecursiveComparison` for DTO
  comparison, collection extraction, no parameter-order ambiguity). Already available on the
  classpath via `spring-boot-starter-test`.
- **Hamcrest** — matcher-based, legacy. Not recommended.
- **Truth** — Google's assertion library. Not recommended.

| Assertion                                  | Usage                     |
|--------------------------------------------|---------------------------|
| `assertEquals(expected, actual)`           | Value equality            |
| `assertNotNull(actual)`                    | Non-null check            |
| `assertNull(actual)`                       | Null check                |
| `assertTrue(condition)`                    | Boolean condition         |
| `assertFalse(condition)`                   | Negated boolean condition |
| `assertThrows(ExceptionClass, executable)` | Exception assertion       |
| `assertDoesNotThrow(executable)`           | No-exception assertion    |

```java
assertNotNull(result);

assertEquals(ROUTE_ID, result.id());

assertThrows(EnduranceTrioException .class, () ->underTest.

create(invalidDTO));

verify(routeRepository, times(1)).

save(expectedEntity);
```

### Bean Validation Tests

Custom validation constraints must be tested with a programmatic `Validator` instance bootstrapped
via `jakarta.validation.Validation`. The class must be **package-private** and requires no
`@ExtendWith` annotation.

- The `Validator` field must be named `underTest`.
- Use a `try-with-resources` block in `@BeforeEach` to acquire and close the
  `ValidatorFactory` (it implements `AutoCloseable`).
- Test both valid and invalid inputs — assert the violation set size and individual violation
  messages.

```java
class RouteSegmentsValidatorTest {

  private Validator underTest;

  @BeforeEach
  void setUp() {
    try (var factory = Validation.buildDefaultValidatorFactory()) {
      underTest = factory.getValidator();
    }
  }

  @Test
  void isValid() {
    var violations = underTest.validate(validRoute);
    assertTrue(violations.isEmpty());
  }

  @Test
  void isValidWithInvalidFirstOrder() {
    Set<ConstraintViolation<RouteDTO>> result = underTest.validate(invalidRoute);
    assertEquals(1, result.size());
    assertEquals("Route must start with a segment of order 1",
        result.iterator().next().getMessage()
    );
  }
}
```

### Controller & Security Tests (Pure Unit)

The `endurancetrio-app` module tests controllers, security filters, security configuration,
and exception handlers using pure Mockito — no Spring context is loaded.

#### Controller Tests

Controller tests use `@ExtendWith(MockitoExtension.class)` with `@Mock` on the service interface
and `@InjectMocks` on the controller implementation. The controller methods are called directly;
`ResponseEntity<EnduranceTrioResponse<T>>` status codes and body structure are asserted.

```java

@ExtendWith(MockitoExtension.class)
class RouteRestControllerTest {

  @Mock
  private RouteService routeService;

  @InjectMocks
  private RouteRestController underTest;

  @Test
  void findAllShouldReturnList() {
    when(routeService.findAll()).thenReturn(List.of(testRoute));

    ResponseEntity<EnduranceTrioResponse<List<RouteDTO>>> response = underTest.findAll();

    assertEquals(HttpStatus.OK, response.getStatusCode());
    assertNotNull(response.getBody());
    assertEquals(200, response.getBody().status());
    assertEquals(1, response.getBody().data().size());
  }
}
```

#### Security Filter Tests

Security filter tests use `mock(HttpServletRequest.class)` for the request, 
`MockHttpServletResponse` for the response, and `mock(FilterChain.class)` for the chain.
Various header combinations (valid, missing, malformed) are exercised.

```java

@ExtendWith(MockitoExtension.class)
class EnduranceTrioAuthFilterTest {

  @Mock
  private AuthenticationManager authManager;

  @InjectMocks
  private EnduranceTrioAuthFilter underTest;

  @BeforeEach
  void setUp() {
    request = mock(HttpServletRequest.class);
    response = new MockHttpServletResponse();
    filterChain = mock(FilterChain.class);
  }

  @Test
  void missingAuthHeaderShouldSkipAuth() {
    when(request.getHeader("Authorization")).thenReturn(null);
    when(request.getHeader("ET-Owner")).thenReturn(null);

    underTest.doFilterInternal(request, response, filterChain);

    verify(authManager, never()).authenticate(any());
    verify(filterChain).doFilter(request, response);
  }
}
```

#### Security Configuration Tests

Configuration tests directly instantiate the config class and use 
`mock(HttpSecurity.class, RETURNS_SELF)` for the fluent `HttpSecurity` API.

```java

@ExtendWith(MockitoExtension.class)
class AppSecurityConfigTest {

  @Mock
  private EnduranceTrioAuthProvider authProvider;

  @Test
  void corsConfigurationSourceShouldConfigureAllowedOrigins() {
    AppSecurityConfig config = new AppSecurityConfig("http://localhost:3000",
        authProvider, entryPoint
    );

    CorsConfigurationSource source = config.corsConfigurationSource();
    CorsConfiguration corsConfig = source.getCorsConfiguration(
        new MockHttpServletRequest("GET", "/api/test"));

    assertNotNull(corsConfig.getAllowedOrigins());
    assertTrue(corsConfig.getAllowedOrigins().contains("http://localhost:3000"));
  }

  @Test
  void securityFilterChainAPIShouldBuildSuccessfully() {
    AppSecurityConfig config = new AppSecurityConfig("*", authProvider, entryPoint);
    HttpSecurity http = mock(HttpSecurity.class, RETURNS_SELF);
    when(http.build()).thenReturn(mock(DefaultSecurityFilterChain.class));

    assertSame(chain, config.securityFilterChainAPI(http));
  }
}
```

#### Exception Handler Tests

Exception handler tests call `@ControllerAdvice` methods directly, asserting that each
`EnduranceTrioError` code maps to the correct HTTP status.

```java

@ExtendWith(MockitoExtension.class)
class EnduranceTrioExceptionHandlerAPITest {

  @InjectMocks
  private EnduranceTrioExceptionHandlerAPI underTest;

  @Test
  void handledExceptionShouldReturnMappedHttpStatus() {
    EnduranceTrioException exception = new EnduranceTrioException(
        new ErrorDTO(EnduranceTrioError.NOT_FOUND));

    ResponseEntity<Object> response = underTest.handledException(exception);

    assertEquals(HttpStatus.NOT_FOUND, response.getStatusCode());
  }
}
```

### Config Class Tests

Configuration classes are tested only when they contain **behavioral logic** — branching, parsing,
or registration — that a unit test can meaningfully verify. Do not add tests that merely assert
instance creation or the presence of annotations: those are declarative, already verified by the
framework and by SonarCloud, and are excluded from coverage metrics via `**/config/**`.

| Config class        | Tested?   | Reason                                                                                                                                                                      |
|---------------------|-----------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `OpenApiConfig`     | No        | Declarative OpenAPI bean configuration with no branching logic. The security-scheme annotations are verified by OpenAPI generation and SonarCloud, not by a unit test.        |
| `WebConfig`         | Partially | `addViewControllers` registers two redirect view controllers — behavioral, so keep `addViewControllersShouldRegisterRedirects`. The `shouldCreateInstance` test is removed.  |
| `AppSecurityConfig` | Yes       | CORS origin parsing and filter-chain construction are behavioral. Keep its test class unchanged.                                                                            |

> **Rule of thumb**: assert behavior, not declaration. If a config class only wires beans or declares
> annotations, leave it untested. If it computes or registers something, test that logic.

### Test Configuration

The file `endurancetrio-app/src/test/resources/application-test.yaml` exists and configures H2
(PostgreSQL compatibility mode) with Flyway pointing to `h2` migration scripts. This configuration
is intended for future integration tests (`@DataJpaTest`, `@SpringBootTest`, etc.) but is **not
currently activated** by any test.

```yaml
spring:
  datasource:
    driver-class-name: org.h2.Driver
    url: jdbc:h2:mem:endurancetrio_tracker;MODE=PostgreSQL;DATABASE_TO_LOWER=TRUE;COLLATION=und
    username: user
    password: password
  flyway:
    baseline-on-migrate: true
    baseline-version: 0
    enabled: true
    locations:
      - classpath:db/migration/ddl/h2
      - classpath:db/migration/dml/h2
    schemas: endurancetrio_tracker
```

> The `COLLATION=und` setting mirrors the PostgreSQL database collation (ICU root
> locale), so H2 orders and compares text the same way as the deployed database.
> Existing PostgreSQL databases created with a different collation must be recreated
> to pick it up; see the database setup section above.

### Flyway in Tests

Flyway migration scripts are **duplicated** for H2 alongside PostgreSQL:

- `src/main/resources/db/migration/ddl/h2/` — H2-specific DDL
- `src/main/resources/db/migration/dml/h2/` — H2-specific DML

When adding a new migration, the H2 variant must be added in the same version as the PostgreSQL
variant. The `application-test.yaml` configures Flyway to use these H2 scripts.

### PostgreSQL migration verification

The `.github/workflows/verify.yml` workflow verifies the codebase on three triggers:

- `pull_request` to `master`
- `push` of tags matching `tracker-v*`
- `workflow_dispatch` (manual run)

It runs two jobs:

- `build-and-test` — executes `./mvnw -B verify javadoc:aggregate` and the optional SonarQube
  Cloud analysis
- `migrations` — runs `PostgresMigrationTest` against a PostgreSQL service container

Both jobs are gated at job level by the `PR_VERIFY` repository configuration variable on pull
request runs: when `vars.PR_VERIFY == 'true'` the jobs run; when the variable is unset or has any
other value, both PR jobs are skipped. Tag pushes and manual dispatches always run both jobs,
regardless of `PR_VERIFY`.

To set the variable in the Tracker repository settings, go to **Settings > Secrets and variables >
Actions > Variables** and create (or update) a repository variable named `PR_VERIFY` with the value
`true`.

The `migrations` job also requires a repository Actions secret named `ET_POSTGRES_TEST_PASSWORD`.
Set it in **Settings > Secrets and variables > Actions > Secrets** to the password used by the
ephemeral PostgreSQL service container (for example, `postgres`). The workflow passes this secret to
both the service container and the test environment so credentials are not hard-coded in the
workflow file.

To run the PostgreSQL migration test locally, start a PostgreSQL instance and execute the test with
all five environment variables set:

```shell
ET_POSTGRES_TEST_URL=jdbc:postgresql://localhost:5432/endurancetrio_test \
  ET_POSTGRES_TEST_USERNAME=postgres \
  ET_POSTGRES_TEST_PASSWORD=postgres \
  ET_POSTGRES_TEST_SCHEMA=endurancetrio_tracker \
  ET_POSTGRES_TEST_OUT_OF_ORDER=false \
  ./mvnw -B -pl endurancetrio-data test -Dtest=PostgresMigrationTest
```

When any of the required `ET_POSTGRES_TEST_*` variables is missing or blank, the test is skipped so
the default local build remains H2-only.

### Future: Spring Context Integration Tests

The sections above document the **current** pure-Mockito test patterns for the `endurancetrio-app`
module (controllers, security, exception handlers). The following starters are also declared in
`endurancetrio-app/pom.xml` and ready for use when Spring-context integration tests are added:

- `spring-boot-starter-webmvc-test` — `@WebMvcTest` + `MockMvc` for controller-layer tests
- `spring-boot-starter-security-test` — Security-aware test utilities (e.g., `@WithMockUser`,
  `RequestPostProcessor`)
- `spring-boot-starter-actuator-test` — Actuator endpoint testing

When writing integration tests that require a Spring context:

1. Use `@ActiveProfiles("test")` to activate the H2/Flyway configuration.
2. Prefer slice tests (`@WebMvcTest`, `@DataJpaTest`) over full `@SpringBootTest`.
3. Do **not** use `@MockBean` — keep Mockito-based service tests pure (no Spring context).
4. Add a `@TestMethodOrder(MethodOrderer.OrderAnnotation.class)` + `@Order(N)` only when test
   ordering is explicitly required.

## Programmatic Version Management

Tracker releases are versioned independently of any integrated repositories. The version is only
incremented when the impact of changes justifies a new release.

### Version Update

The project provides the `set-version.sh` script to update the version across all Maven
modules (POM files). Replace the placeholder in the command below and execute it:

```shell
./set-version.sh {VERSION_NUMBER}
```

> **Placeholder Definition**
>
> + **{VERSION_NUMBER}** : The new Semantic Version number to be applied across all Maven modules.

The script also accepts an optional `--commit` flag to automatically create a git commit:

```shell
./set-version.sh {VERSION_NUMBER} --commit
```

To also create the release tag in one step, add the `--tag` flag. The tag is created locally
only and is **not** pushed:

```shell
./set-version.sh {VERSION_NUMBER} --commit --tag
```

To publish the commit and the tag to `origin`, add the `--push` flag. It pushes the current
branch first, then pushes `tracker-v{VERSION_NUMBER}` if it exists locally and its commit is
an ancestor of the branch:

```shell
./set-version.sh {VERSION_NUMBER} --commit --tag --push
```

Additional options:

- `--dry-run` prints the planned actions without modifying any file or touching the remote.
- `--remote <name>` uses a remote other than `origin` (default: `origin`).
- `--tag-name <name>` overrides the tag name (default: `tracker-v<version>`).
- `--push-only` skips version update, commit, and tag creation and only publishes the branch and
  tag to `<remote>`. This is intended for publishing an already-created tag to a fork after that
  fork has been synced:

  ```shell
  # 1. Release to origin
  ./set-version.sh {VERSION_NUMBER} --commit --tag --push

  # 2. After syncing the fork to origin, publish the tag to the fork
  ./set-version.sh {VERSION_NUMBER} --push-only --remote organization
  ```

  `--push-only` requires either a version number or `--tag-name`.

`--tag` requires `--commit`, so the tag always points at the commit that contains the version
change, and it refuses `-SNAPSHOT` versions, because tags represent released state only. It also
aborts if the tag already exists locally or on the remote. The script refuses to run when the
tracked working tree is dirty, and it fetches from the remote first so the existence and
divergence checks are up to date. Re-running is safe: a commit with no staged changes is skipped
instead of failing. See [Version Tagging](#version-tagging) for the tag name and message format.

#### Manual fallback

If you prefer to update the version manually (or need to revert changes), the Maven commands are
still available:

```shell
./mvnw versions:set -DnewVersion={VERSION_NUMBER}
```

To revert uncommitted changes made by `versions:set`:

```shell
./mvnw versions:revert
```

To commit the changes made by `versions:set` (removes the backup files):

```shell
./mvnw versions:commit
```

### Version Tagging

All releases must be tagged using **annotated** tags (created with the `-a` flag) following
the pattern:

    tracker-vX.Y.Z

> ***X*** : Major version number
>
> ***Y*** : Minor version number
>
> ***Z*** : Patch version number

For example, version `1.0.0` is tagged as `tracker-v1.0.0`.

`./set-version.sh {VERSION_NUMBER} --commit --tag` performs the two steps below automatically. To do
them manually, create an annotated tag with a release message:

```shell
git tag -a tracker-vX.Y.Z -m "vX.Y.Z"
```

Push the tag to the remote repository:

```shell
git push origin tracker-vX.Y.Z
```

### Tag Rules

- Tags are immutable
- Tags represent released state only
- Tags are the ONLY safe merge anchors for integration merges
- Namespacing avoids tag collisions between integrated repositories (e.g., `tracker-vX.Y.Z`
  tags in the Tracker repo)

### Release publication

Code and release tags are pushed to `origin` (`EnduranceCode/endurancetrio-tracker`). GitHub
releases, their bodies and the published Docker images come from the organization repository
`endurancetrio/endurancetrio-tracker` (remote `organization`); see
[AGENTS.md](../AGENTS.md#tracker-release-topology-dual-repo) for the dual-repo topology.

The `organization` remote is publish-only: code flows from `origin` to `organization`, never
the other way. Do not pull, fetch or merge from it — plain `git pull` uses `origin/master`.

When a release is published, `.github/workflows/publish-image.yml` validates that the tag matches
`tracker-vX.Y.Z` and that its commit is on `master`, then refuses to overwrite an already published
image tag before building and pushing the image. The build runs `./mvnw -B verify` so the image is
only published from a tree that passes the tests and the JaCoCo coverage gate. Manual
`workflow_dispatch` runs build a `sha-<sha>-<suffix>` staging tag on the same immutable-tag rule.

Release notes are archived in [`docs/release-notes/`](release-notes) as `vX.Y.Z.md`. Each file is
the verbatim body of the GitHub release published on the organization repository, which is the
source of truth. See [AGENTS.md](../AGENTS.md#release-notes).

## SonarQube Cloud Configuration

The **EnduranceTrio Tracker** project uses [SonarQube Cloud](https://sonarcloud.io/) for continuous
code quality inspection. The repository is linked to SonarQube Cloud via the GitHub App integration,
which automatically decorates pull requests with analysis results.

The project uses **CI-based analysis** through the `build-and-test` job in
[`.github/workflows/verify.yml`](../.github/workflows/verify.yml). **Automatic Analysis is
disabled** in SonarQube Cloud because both analysis methods conflict; if it is re-enabled, CI
analyses fail.

### Workflow Triggers and `PR_VERIFY`

The SonarQube Cloud analysis runs as part of the existing verification workflow, which keeps its
existing triggers:

- `pull_request` to `master`
- `push` of `tracker-v*` tags
- manual `workflow_dispatch`

The `build-and-test` job is gated by the `PR_VERIFY` repository variable and is skipped on pull
requests unless `vars.PR_VERIFY == 'true'`. Tag pushes and manual dispatches run regardless of
`PR_VERIFY`. The job runs in two steps. First, `./mvnw -B verify javadoc:aggregate` builds, tests
and generates the JaCoCo reports without any SonarQube credential. Second, `./mvnw -B sonar:sonar`
runs the analysis, reusing the `target/` output of the first step in the same workspace.
`SONAR_TOKEN` is exposed only to the second step, so the test JVMs never receive it. The job uses
the same Temurin Java 25 setup and SHA-pinned `actions/checkout` / `actions/setup-java` actions
as the verification workflow, with `fetch-depth: 0` for SCM metadata and
`persist-credentials: false` so the checkout does not keep `GITHUB_TOKEN` in `.git/config`.

Pull requests from forks do not receive repository secrets, so the analysis step is skipped for
them through its `if` condition: the fork build and tests still run, and only the analysis is
skipped.

The `Analyze with SonarQube Cloud` step is additionally gated by the `SONAR_ENABLED` **repository
variable**: it runs only when `vars.SONAR_ENABLED == 'true'` and the event is not a fork pull
request. When `SONAR_ENABLED` is unset or `'false'`, the step is skipped while the `build-and-test`
job still builds, tests and generates Javadoc. `PR_VERIFY` is unchanged and continues to control
only whether the `build-and-test` and `migrations` jobs run on pull requests.

Behaviour change from Automatic Analysis: Automatic Analysis analysed every pull request, whereas CI
analysis runs only on pull requests when `PR_VERIFY` is `'true'`. Pull requests opened while the
variable is unset or `'false'` receive no SonarQube Cloud analysis or decoration.

On `tracker-v*` tag pushes the scanner logs a warning that the Git reference is a tag rather than
a branch and does not configure a branch or pull request automatically; the analysis is attributed
to the project's default branch (`master`).

### Repository Configuration

The following configuration is in place for the project:

1. **`pom.xml`** — the root POM defines the SonarQube Cloud analysis properties and pins the
   SonarScanner for Maven plugin version (`sonar-maven-plugin.version`):
    - `sonar.organization` — the SonarQube Cloud organization (`endurancecode`)
    - `sonar.projectKey` — `endurancecode_endurancetrio-tracker`
    - `sonar.exclusions` — excludes SQL migration scripts from analysis
    - `sonar.cpd.exclusions` — excludes SQL migration scripts from duplication detection
    - `sonar.coverage.exclusions` — excludes boilerplate code (`**/model/entity/**`,
      `**/model/enumerator/**`, `**/config/**`) and CI helper scripts (`.github/**`) from
      coverage metrics

   The SonarScanner for Maven reads its configuration from `pom.xml` and command-line `-D`
   arguments, not from `sonar-project.properties`. Coverage reports are generated by JaCoCo during
   `verify` and picked up automatically from each module's `target/site/jacoco/jacoco.xml` location.

2. **GitHub Actions secret `SONAR_TOKEN`** — a SonarQube Cloud user token with the **Analyze
   Projects** permission, stored in the repository secrets for the workflow.
3. **`.sonarcloud.properties`** — configuration for SonarQube Cloud Automatic Analysis only; it is
   not used by the CI workflow while Automatic Analysis remains disabled.
4. **GitHub Actions repository variable `SONAR_ENABLED`** — set to `'true'` in repositories where
   CI-based SonarQube Cloud analysis should run. When unset, the `Analyze with SonarQube Cloud` step
   in [`.github/workflows/verify.yml`](../.github/workflows/verify.yml) is skipped and the
   `build-and-test` job still builds, tests and generates Javadoc. This must be a **repository
   variable** (Settings → Secrets and variables → Actions → Variables).

### Manual Analysis (CLI)

Manual analysis uses the same `sonar-maven-plugin` and `pom.xml` configuration as the workflow and
requires Automatic Analysis to remain disabled.

1. Generate a SonarQube Cloud token at **[Account → Security](https://sonarcloud.io/account/security)**
   with the **Analyze Projects** permission.
2. Set it as an environment variable:

   ```shell
   export SONAR_TOKEN=your_sonarcloud_token
   ```

3. Confirm that **Automatic Analysis** is disabled in the SonarQube Cloud project settings
   (**Project Settings → Administration → Analysis Method → "Other CI"**). If Automatic Analysis is
   enabled, the scanner will fail with a conflict error.

4. Run the analysis from the repository root:

   ```shell
   ./mvnw verify sonar:sonar
   ```

   This will:
    - Build the project and run all tests (generating the JaCoCo coverage reports)
    - Execute the SonarScanner using the properties defined in `pom.xml`
    - Send the analysis results (including coverage) to SonarQube Cloud
    - Apply all configured exclusions (CPD, analysis, and coverage)

Do not re-enable Automatic Analysis after the manual run while the CI workflow is active.

Results are available in the
[SonarQube Cloud dashboard](https://sonarcloud.io/project/overview?id=endurancecode_endurancetrio-tracker).

## Security Scanning

The **EnduranceTrio Tracker** repository uses a free security scanning stack coordinated by
[`.github/workflows/security.yml`](../.github/workflows/security.yml), with Maven dependency graph
submission in
[`.github/workflows/dependency-submission.yml`](../.github/workflows/dependency-submission.yml).
SonarQube Cloud analysis is handled by the `build-and-test` job in
[`.github/workflows/verify.yml`](../.github/workflows/verify.yml); the security tools upload SARIF
results to GitHub code scanning only.

### Workflow Triggers and `PR_VERIFY`

The `Security` workflow runs on:

- `pull_request` to `master`
- `push` of `tracker-v*` tags
- a weekly schedule at Saturday 03:00 UTC (`cron: '0 3 * * 6'`)
- manual `workflow_dispatch`

Jobs that run on pull requests (`codeql`, `dependency-review` and `trivy`) are gated by the
`PR_VERIFY` repository variable and are skipped unless `vars.PR_VERIFY == 'true'`. Tag pushes, the
scheduled run and manual dispatches run their applicable jobs regardless of `PR_VERIFY`.

### Jobs and Tools

| Job                 | Trigger                                   | Tool and purpose                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    |
|---------------------|-------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `codeql`            | Every event (PR gated by `PR_VERIFY`)     | GitHub CodeQL Java/Kotlin static analysis with a manual Maven build; uploads SARIF to GitHub code scanning without failing on findings.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| `dependency-review` | Pull requests only (gated by `PR_VERIFY`) | GitHub Dependency Review; fails when a pull request introduces a `HIGH` or `CRITICAL` vulnerable dependency.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| `trivy`             | Every event (PR gated by `PR_VERIFY`)     | Trivy filesystem and configuration scan (`misconfig,secret`, `trivy-fs` SARIF category) on every event. Two application dependency passes scan the packaged `endurancetrio-app/target` fat JAR: a gating pass (`HIGH`/`CRITICAL` fixed findings only) that can fail the job, and a non-gating reporting pass (all severities, including unfixed findings) uploaded as the `trivy-deps` SARIF category. On `tracker-v*` tags, the weekly schedule and `workflow_dispatch`, the Docker image is built and scanned the same way with a gating pass and a reporting pass uploaded as `trivy-image`. The job runs `./mvnw -DskipTests -Djacoco.skip=true install` first so the fat JAR and local Maven cache are available to the scans. |

Every third-party action is pinned to a full 40-character commit SHA with a version comment.

### Maven Dependency Graph Submission

`dependency-review` compares the dependency snapshots attached to the pull request base SHA
(`pull_request.base.sha`, the current `master` commit) and head SHA (`pull_request.head.sha`).
GitHub's static manifest parsing only records direct dependencies from `pom.xml`, while versions
inherited from the Spring Boot parent BOM and properties remain unresolved, so version and BOM
bumps can appear as no dependency difference (`Scanned Files: None`). To make review see the full
resolved Maven graph, the `dependency-submission` job in
[`.github/workflows/dependency-submission.yml`](../.github/workflows/dependency-submission.yml)
runs on:

- `pull_request` to `master`, gated by `PR_VERIFY` and limited to same-repository pull requests,
  checking out `pull_request.head.sha` and submitting a snapshot for that head SHA
- `push` to `master`, checking out `github.sha` and submitting a baseline snapshot for every
  `master` commit

The push trigger deliberately runs for every `master` commit instead of filtering on `pom.xml`
paths. Any `master` commit can become the `pull_request.base.sha` of a later pull request, so
skipping a docs or skills commit would leave the next review comparing a resolved head snapshot
with an unresolved base snapshot. Pull request snapshots cannot cover this because rebase, squash
and merge commits create new `master` SHAs that do not match `pull_request.head.sha`. Merge-only
triggers are not used because GitHub has no separate merge event, and a `pull_request: [closed]`
trigger would attribute snapshots to `pull_request.head.sha` rather than to the new `master`
commit.

The submission job needs `contents: write` to call the dependency submission API. Fork pull
requests are skipped because their `GITHUB_TOKEN` is read-only.

Because submission and review run in separate workflows, `dependency-review` sets
`retry-on-snapshot-warnings: true` and `retry-on-snapshot-warnings-timeout: 300` so it retries for
up to five minutes while waiting for the head snapshot to arrive.

### Reading Trivy Results

The Trivy steps scan with SARIF output, so the raw job log only shows the exit code. To find why a
`trivy` job failed:

- **Job summary** — open the run's **Summary** page. The `Summarize Trivy filesystem findings`,
  `Summarize Trivy dependency findings` (and, on tags, weekly schedules and dispatches, `Summarize
  Trivy Docker image findings`) steps list findings with their severity, rule ID, file and line. The
  dependency and image summaries come from the reporting scans and include every severity, including
  unfixed findings; the filesystem summary covers its gating findings. The same table is printed to
  the job log by `.github/scripts/trivy-summary.py`.
- **Code scanning** — the **Security** tab filtered by tool `Trivy` shows the same alerts, split by
  the `trivy-fs`, `trivy-deps` and `trivy-image` categories. The `trivy-deps` and `trivy-image`
  categories include `LOW`/`MEDIUM` and unfixed findings as non-gating alerts.

The Trivy vulnerability scans are split into two passes:

- **Gating scans** (`Scan repository filesystem and configuration`, `Gate application dependencies`
  and `Gate Docker image`) set `severity: HIGH,CRITICAL`, `limit-severities-for-sarif: true`,
  `ignore-unfixed: true` and `exit-code: '1'`. They fail the job only for `HIGH` or `CRITICAL`
  findings that have a published fix; lower-severity and unfixed findings never block a pull
  request.
- **Reporting scans** (`Report application dependencies` and `Report Docker image`) set
  `severity: UNKNOWN,LOW,MEDIUM,HIGH,CRITICAL` and `limit-severities-for-sarif: false` to include
  all severities, set `ignore-unfixed: false`, and use `exit-code: '0'`. They run even when a gating
  scan fails (`if: ${{ !cancelled() }}`) and upload full SARIF to GitHub code scanning as
  `trivy-deps` and `trivy-image`. This matches the scope IntelliJ/Mend reports without making builds
  fail on vulnerabilities that have no fix.

The reporting scans intentionally surface more findings than the gate, so the Security tab and job
summaries can contain more alerts than the gating scans; these are informational and can be
dismissed or tracked separately. The filesystem and configuration scan remains a single gating scan
because misconfiguration and secret findings are directly actionable in the repository.

All Trivy steps use `version: latest` through the `version` input of `trivy-action`, so they install
the newest Trivy release on each run. The vulnerability database is always downloaded fresh, so
results stay current either way. A new Trivy release can add rules that fail the gate on
unchanged code; the weekly scheduled run surfaces such changes before they block a pull request.
To pin again for reproducibility, set `version` to a release tag such as `v0.77.0`.

The dependency scan intentionally uses `trivy rootfs` on the packaged fat JAR instead of `trivy fs`
on the repository. `trivy fs` parses `pom.xml`, but the module POMs inherit dependency versions from
the Spring Boot parent BOM and `target/` is gitignored, so Trivy cannot resolve the child
dependencies and does not inspect the JARs; the scan reports zero Maven dependencies. The fat JAR
contains every runtime dependency under `BOOT-INF/lib`, which `trivy rootfs` inspects directly. The
Trivy vulnerability database can also lag behind vendor databases for very recent advisories; the
weekly scheduled run keeps re-checking the current dependency set as the database catches up.

The current scope is deliberately limited to runtime dependencies packaged in the fat JAR (the
artifact that ships). Test-only and build-time Maven dependencies are not included, so this is not
full IntelliJ/Mend Maven-model coverage. To extend the scan to Mend-style test-scope coverage in the
future, scan the resolved Maven dependency graph instead of only the fat JAR: for example, generate
an aggregate CycloneDX SBOM with `org.cyclonedx:cyclonedx-maven-plugin:makeAggregateBom` and
`-DincludeTestScope=true`, then scan it with `trivy sbom`, or copy the resolved dependencies with
`dependency:copy-dependencies -DincludeScope=test` and scan the output directory with
`trivy rootfs`. If build-plugin dependencies are also required, include them explicitly in the SBOM
or scan. Keep the same gating/reporting split and SARIF categories, and account for the extra build
time and additional test-dependency findings in the Security tab and job summaries.

### Accepted Trivy Findings

[`.trivyignore`](../.trivyignore) at the repository root lists the accepted findings the Trivy scans
must not report. Both the gating and reporting passes pass the ignore file to Trivy, so an accepted
finding is excluded from the gate and from the non-gating SARIF alerts. Each entry is documented in
the file with its justification. Currently it accepts `AVD-DS-0002` (the image runs as root): the
entrypoint starts as root to map PUID/PGID and then drops privileges to `APP_USER` with `su-exec`,
so a `USER` directive would break that mapping. Add an entry only with a documented justification.

### Dependabot

Dependabot vulnerability alerts are enabled in the repository settings so vulnerable dependencies
raise alerts without Dependabot-authored pull requests. Dependabot security updates remain
disabled, and there is no `.github/dependabot.yml`; pull request dependency risk is covered by
Dependency Review instead.

### Local Scans

Run the filesystem and configuration scan locally from the repository root:

```shell
trivy fs --scanners misconfig,secret --severity HIGH,CRITICAL --ignore-unfixed .
```

Build the application and scan its packaged dependencies. The first command mirrors the CI gate;
the second runs the full reporting scan with all severities and unfixed findings:

```shell
./mvnw -B package -DskipTests
trivy rootfs --scanners vuln --severity HIGH,CRITICAL --ignore-unfixed endurancetrio-app/target
trivy rootfs --scanners vuln --ignore-unfixed=false endurancetrio-app/target
```

Build the image and scan it for image vulnerabilities:

```shell
./mvnw -B package -DskipTests
docker build -t endurancetrio-tracker:local .
trivy image --severity HIGH,CRITICAL --ignore-unfixed endurancetrio-tracker:local
trivy image --ignore-unfixed=false endurancetrio-tracker:local
```
