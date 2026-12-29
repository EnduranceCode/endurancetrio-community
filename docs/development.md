# Development Guide

This document covers development setup and practices for the **EnduranceTrio** project. For
an overview of the project, see the [main README.md](../README.md).

## Table of Contents

1. [Technology Stack](#technology-stack)
2. [Repository and Release Topology](#repository-and-release-topology)
3. [API Key Management](#api-key-management)
4. [Database](#database)
5. [Tracker Domain Development](#tracker-domain-development)
6. [Installation](#installation)
7. [Run the application](#run-the-application)
8. [Code & Naming Conventions](#code--naming-conventions)
9. [Testing](#testing)
10. [Programmatic Version Management](#programmatic-version-management)
11. [Updating Webpack Dependencies](#updating-webpack-dependencies)
12. [Building Custom Images with Workflow Dispatch](#building-custom-images-with-workflow-dispatch)
13. [SonarQube Cloud Configuration](#sonarqube-cloud-configuration)
14. [Security Scanning](#security-scanning)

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
- **Webpack** - Frontend asset bundling, triggered automatically by the Maven build

## Repository and Release Topology

EnduranceTrio uses a dual-repository model:

- **Source repository (personal account):**
  [`EnduranceCode/endurancetrio-community`](https://github.com/EnduranceCode/endurancetrio-community)
- **Release and image publishing repository (organization account):**
  [`endurancetrio/endurancetrio-community`](https://github.com/endurancetrio/endurancetrio-community)

This means day-to-day development and documentation updates happen in the personal repository,
while release publishing and Docker image publication are executed in the organization repository.

Docker images are published to:

`ghcr.io/endurancetrio/endurancetrio-community`

> **Note:** Deployment should use image tags published from the organization repository.

## API Key Management

### Overview

The **EnduranceTrio** REST API uses secure API key authentication. All API keys are stored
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
for the **EnduranceTrio** application:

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

Create the schema for the **EnduranceTrio** application:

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

Install the PostgreSQL `pg_trgm` extension in the application schema. This extension is required by
the accent-folded athlete search indexes created by Flyway. Install it as a PostgreSQL administrator
so the application user does not need database-wide `CREATE` permission:

```sql
CREATE EXTENSION IF NOT EXISTS pg_trgm WITH SCHEMA {SCHEMA_NAME};
```

Confirm the extension installation:

```sql
SELECT extname, extnamespace::regnamespace FROM pg_extension WHERE extname = 'pg_trgm';
```

The result should show `pg_trgm` in `{SCHEMA_NAME}`. The extension must be installed in the
application schema because Flyway resolves the `gin_trgm_ops` operator class using that schema.

[Create a user](https://www.postgresql.org/docs/current/sql-createuser.html) for the
**EnduranceTrio** database/schema management:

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
**EnduranceTrio** schema user:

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

### Dropping the Database, Schema, and Application User

To start fresh from a clean slate (e.g., after many incremental Flyway migrations, to reset
corrupted data, or to exercise the whole setup again), the database, schema, and application user
created in the [previous section](#database-schema-and-application-user-setup) can be dropped and
recreated. The steps below reverse, in order, those setup steps.

> **Warning:**
>
> All commands in this section are **destructive and irreversible**. The database, schema,
> and application user are permanently removed. Ensure the application is stopped and that you
> no longer need any of the stored data before proceeding.

1. **Stop the application**

    Ensure that no instance of the **EnduranceTrio** application is running, so that no active
    connections are held on the database:

    - Stop the `EnduranceTrioApplication` run configuration in IntelliJ, or
    - Interrupt the `./launch-app.sh` process started in a terminal.

2. **Login into the PostgreSQL server** as an administrator:

    ```shell
    sudo -u postgres psql
    ```

3. **Drop the database**

    Replace the placeholder in the below command as appropriate and execute it to
    [drop](https://www.postgresql.org/docs/current/sql-dropdatabase.html) the **EnduranceTrio**
    database. The `WITH (FORCE)` option (PostgreSQL 13 or later) automatically terminates any
    lingering connections that would otherwise block the drop:

    ```sql
    DROP DATABASE IF EXISTS {DATABASE_NAME} WITH (FORCE);
    ```

    > **Placeholder Definition**
    >
    > + **{DATABASE_NAME}** : The name chosen for the new database;

    Confirm that the database was dropped:

    ```sql
    \l
    ```

    > **Note:**
    >
    > Dropping the database also removes the application schema and all its objects (tables,
    > sequences, indexes, and the `pg_trgm` extension installed in that schema), so no separate
    > schema or extension cleanup is required.

    For PostgreSQL versions older than 13, terminate active connections manually before dropping
    the database:

    ```sql
    SELECT pg_terminate_backend(pid)
    FROM pg_stat_activity
    WHERE datname = '{DATABASE_NAME}' AND pid <> pg_backend_pid();
    ```

4. **Drop the application user**

    Replace the placeholder in the below command as appropriate and execute it to
    [drop](https://www.postgresql.org/docs/current/sql-dropuser.html) the **EnduranceTrio**
    database/schema management user:

    ```sql
    DROP ROLE IF EXISTS {USERNAME};
    ```

    > **Placeholder Definition**
    >
    > + **{USERNAME}** : The account name in the PostgreSQL Server;

    Confirm that the user was dropped:

    ```sql
    \du
    ```

    If the drop fails with *"cannot be dropped because some objects depend on it"* (for example,
    because the user owns objects in another database), first reassign or drop those objects while
    still connected as an administrator, and then retry:

    ```sql
    REASSIGN OWNED BY {USERNAME} TO postgres;
    DROP OWNED BY {USERNAME};
    DROP ROLE IF EXISTS {USERNAME};
    ```

5. **Exit the PostgreSQL server**

    ```sql
    \q
    ```

6. **Recreate the database, schema, and application user**

    Follow the [Database, Schema, and Application User Setup](#database-schema-and-application-user-setup)
    section to recreate the database, schema, `pg_trgm` extension, and user from scratch. Flyway
    then recreates all tables and baseline data on the next application startup.

    To recreate the initial tracker account on startup, set the `FIRST_OWNER` and `FIRST_HASH`
    environment variables again before starting the application (see the
    [Initialize First Account via Environment Variables](#initialize-first-account-via-environment-variables)
    section).

    > **Note:**
    >
    > For local development the default values are the database `dev_endurancetrio_community` set in
    > `application-local.yaml` and the schema `endurancetrio_hub` set in `application.yaml`. The
    > database user is the one configured in `application-secrets.yaml`.

### Troubleshooting

**Connection refused**: Ensure PostgreSQL is running:

```bash
sudo systemctl status postgresql
```

**Permission denied**: Verify user has proper grants:

```sql
SELECT * FROM information_schema.role_table_grants  WHERE grantee = '{USERNAME}';
```

If the error mentions `permission denied to create extension "pg_trgm"`, install the extension as a
PostgreSQL administrator:

```sql
CREATE EXTENSION IF NOT EXISTS pg_trgm WITH SCHEMA {SCHEMA_NAME};
```

Alternatively, grant the application user database-level `CREATE` permission and restart the
application so Flyway can install the trusted extension:

```sql
GRANT CREATE ON DATABASE {DATABASE_NAME} TO {USERNAME};
```

The failed Flyway migration is rolled back and will be retried on the next application startup.

## Tracker Domain Development

The Tracker domain (IoT telemetry ingestion and GeoJSON route management) is developed in its own
[`endurancetrio-tracker`](https://github.com/EnduranceCode/endurancetrio-tracker) repository and
incorporated into this project via `git merge`.

This dual-repo approach allows the Tracker to evolve independently while its code is periodically
merged back into this repository. The Tracker API surface is fully integrated and documented in
[`docs/api-endpoints-tracker.md`](./api-endpoints-tracker.md).

Shared dependencies — Java, Spring Boot, Maven plugins and any dependency that also exists in the
tracker `pom.xml` — are upgraded in the tracker first, released as a `tracker-vX.Y.Z` tag, and then
merged here. Shared changes to the `common` and `config` packages, and to the deployment assets under
`apache/` and `docker/`, follow the same tracker-first rule. Community-only work may be done in this
repository. The complete integration workflow, merge steps, and conflict resolution are documented in
[`docs/tracker-integration.md`](./tracker-integration.md).

### Issue Tracking

Tracker-domain code is planned and implemented in the
[`endurancetrio-tracker`](https://github.com/EnduranceCode/endurancetrio-tracker) repository;
community-owned code is planned and implemented here. Both repositories are planned through the
EnduranceTrio organisation's internal process, which is not public.

A fix found during an integration follows the same split. Tracker-domain code, and shared build,
deployment or Java baseline work that also exists in the tracker repository, goes to the tracker
first and reaches this repository through a `tracker-vX.Y.Z` merge; community-only code is fixed
here. Plan shared work as two linked issues, the tracker one first and the community one depending on
the tracker release.

## Installation

### 1. Prerequisites

- [Java 25](https://javaalmanac.io/jdk/25/) or higher
- [Apache Maven](https://maven.apache.org/)
- [PostgreSQL](https://www.postgresql.org/)

### 2. Clone the repository

```shell
git clone git@github.com:EnduranceCode/endurancetrio-community.git
cd endurancetrio-community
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
- **Set Google AdSense publisher ID** (optional): replace `{GOOGLE_ADSENSE_ID}` with your
  Google AdSense publisher ID (e.g., `ca-pub-xxxxxxxxxxxxxx`).
- **Set Ko-fi and social IDs** (optional): replace `{KOFI_USER_ID}`, `{FACEBOOK_PAGE_ID}`,
  and `{TWITTER_SITE}` with your platform identifiers.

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

The Maven build automatically installs the required Node.js/npm toolchain for the app module,
executes `npm ci`, bundles the frontend with Webpack, and packages the generated assets under the
Spring Boot static resource path in the final JAR.

The Maven version is pinned by `.mvn/wrapper/maven-wrapper.properties` and is currently **3.10.2**.
Maven 3.10 moved to Maven Resolver 2.x, aligning dependency resolution with Maven 4, so this pin is
kept in step with the Java and Spring Boot versions. Under Resolver 2 you may see two harmless
`Could not transfer metadata /.meta/prefixes.txt ... HTTP Status: 401` warnings from repositories
declared in Flyway's transitive POMs. They are an upstream prefix-file discovery issue
([apache/maven#13050](https://github.com/apache/maven/issues/13050)) and do not affect resolution.

The default Maven frontend build uses the production Webpack mode. Production assets are minified,
do not emit source maps, and optimize raster images copied by Webpack. Development builds keep
source maps enabled for browser debugging.

The selected Webpack script is controlled by the Maven property `frontend.build.script`.
The app module defaults it to `build:prod`, which keeps standard Maven packaging and
`./launch-app.sh` aligned with production-safe frontend output.

Frontend source files live in `endurancetrio-app/src/main/resources/webpack/`.
Generated frontend assets are written to
`endurancetrio-app/target/generated-resources/frontend/static/` during the build.

For standalone frontend work inside `endurancetrio-app/src/main/resources/webpack/`, the available
npm scripts are:

- `npm run generate:icons` - generate icon CSS classes from `icons.config.json`
- `npm run build:dev` - development bundle with source maps
- `npm run build:prod` - production bundle without source maps
- `npm run build:watch` - continuous development rebuilds with source maps
- `npm run format:html` - fix template style and attribute order
- `npm run format:check` - check formatting and linting, including templates, without rewriting files

Icons are generated via `scripts/generate-icons.js`. The `prebuild:*` hooks run it automatically
before every webpack build, so you rarely need to call it directly. To add a new icon, edit
`icons.config.json` (add an MDI name or a custom path in `src/icons/`) and rebuild - the prebuild
hook regenerates the SCSS.

## Run the application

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

A helper script, `launch-app.sh`, is provided to streamline local development. It performs a full
Maven build, including frontend asset generation, and then starts the application using the
packaged JAR with the **local** profile enabled:

```shell
./launch-app.sh
```

This project also includes IntelliJ run configurations stored in the `.run/` folder. After opening
the project in [IntelliJ](https://www.jetbrains.com/idea/), the available run configurations are:

| Configuration              | Type        | Purpose                                                                                                                                                                 |
|----------------------------|-------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `EnduranceTrioApplication` | Application | Starts Spring Boot with the `local` profile. Pre-launch tasks: `Make` (Java compilation) + `GenerateFrontendAssets` (one-time frontend build).                          |
| `GenerateFrontendAssets`   | Maven       | One-time development frontend build (`build:dev` with source maps). Invoked automatically as pre-launch task by `EnduranceTrioApplication`.                             |
| `FrontendAssetsWatch`      | npm         | Runs `npm run build:watch` — continuously rebuilds SCSS and JS on change, writing output directly to `target/classes/static/`. Run in a separate tab alongside the app. |

### Hot Reload

The project uses Spring Boot DevTools and a webpack watch build for fast development feedback.
DevTools restarts the application when Java classes change. Templates and frontend assets are read
directly from their source or build output, so a manual browser refresh (`Ctrl/Cmd+R`) is all that
is needed after saving them.

Spring Boot's LiveReload server is not used: it is deprecated with no replacement. There is no
inline client script and no WebSocket listener on port `35729`.

#### Template changes (`.html`)

Templates are read directly from the source tree using a `file:` prefix (configured in
`application-local.yaml`), with Thymeleaf caching disabled. Saving a template needs no build step
and no restart: refresh the browser to see the change.

#### XML sitemap template (`.xml`)

`templates/sitemap.xml` is rendered in XML template mode (`TemplateMode.XML`) by
`SitemapController`. XML mode ignores the `data-th-*` prefix used in HTML templates, so the sitemap
uses `th:*` attributes and declares `xmlns:th`. Because the file is a Thymeleaf template, it carries
`th:*` attributes that exist in no published schema, so XML schema validation (including IntelliJ
IDEA's, which additionally cannot download the sitemaps.org schema on restricted networks) reports
warnings on it. This is expected and harmless: the rendered `/sitemap.xml` output is the valid
document, as verified by `SitemapControllerTest`. To silence the IntelliJ warnings once per machine,
press Alt+Enter on the reported URI and choose *Ignore external resource*.

#### Frontend changes (`.scss`, `.js`)

For continuous frontend rebuilds, run `FrontendAssetsWatch` in a separate IntelliJ run tab.
Webpack watches the source files and rebuilds to `target/classes/static/` on every change
(the `WEBPACK_OUTPUT_DIR` env var is set in the run config). Refresh the browser to pick up the
rebuilt assets.

#### What happens when files change

| Change                       | What happens                                                                 |
|------------------------------|------------------------------------------------------------------------------|
| Thymeleaf template (`.html`) | Read from source on the next request → refresh the browser                   |
| Frontend (`.scss`, `.js`)    | Webpack watch rebuilds to `target/classes/static/` → refresh the browser     |
| Java class                   | IntelliJ offers a hotswap button (no restart needed for method body changes) |

#### Profile safety

All hot-reload features are scoped to the `local` profile only:

- `spring.thymeleaf.cache: false` — only in `application-local.yaml`; production uses `cache: true`
- DevTools — only active when running from an IDE or `spring-boot:run`; excluded from the
  production JAR by the Spring Boot Maven plugin
- No browser auto-refresh client is rendered in any profile

### Testing Error Pages

A test controller, gated to the `local` profile, provides endpoints for verifying the layout
and behavior of error pages during development.

| URL                                 | HTTP Code | Error Page  |
|-------------------------------------|-----------|-------------|
| `/{language:en\|pt}/test/error-400` | 400       | `error/400` |
| `/{language:en\|pt}/test/error-403` | 403       | `error/403` |
| `/{language:en\|pt}/test/error-404` | 404       | `error/404` |
| `/{language:en\|pt}/test/error-500` | 500       | `error/500` |

- **400** — throws an `EnduranceTrioException` with code 400, caught by the exception handler.
- **403** — throws an `EnduranceTrioException` with code 403, caught by the exception handler.
- **404** — throws an `EnduranceTrioException` with code 404, caught by the exception handler.
- **500** — throws an unhandled `RuntimeException`, caught by the catch-all handler.

Alternatively, to trigger a 403 through Spring Security's actual CSRF rejection rather than the test
controller, paste the following in the browser DevTools console:

```javascript
document.body.appendChild(
  Object.assign(document.createElement('form'), {method:'POST', action:'/en/events'})
).submit();
```

This submits a form without the `_csrf` token, causing an `AccessDeniedException` that the servlet
container forwards to the `/error` path, where `EnduranceTrioErrorController` renders the 403 page.
Replace `/en/events` with `/pt/events` for the Portuguese version.

#### Profile safety

The controller is annotated with `@Profile("local")`, so it is never instantiated outside
the `local` profile and poses no risk in production deployments.

#### Notes

- Refresh the browser after changing a template or a frontend asset. Error pages are no
  exception: the browser URL does not change on error, so the new markup is only visible after
  a refresh.
- The language selector works on error pages: switching between `en` and `pt` in the URL
  changes the rendered locale.

### Running the application (IntelliJ)

1. Select `EnduranceTrioApplication` from the run configuration dropdown
2. Click `Run` (`Shift + F10`) — the app starts with a one-time frontend build
3. If editing SCSS or JS, also run `FrontendAssetsWatch` in a separate tab

### Running the application (CLI)

Use `launch-app.sh` which performs a full Maven build (including frontend asset generation)
and then starts the application using the packaged JAR with the `local` profile. For continuous
frontend rebuilds in a separate terminal, set `WEBPACK_OUTPUT_DIR` to point at
`target/classes/static/` so webpack writes directly to the path Spring Boot serves:

```shell
WEBPACK_OUTPUT_DIR=$(pwd)/endurancetrio-app/target/classes/static \
  npm --prefix endurancetrio-app/src/main/resources/webpack run build:watch
```

## Code & Naming Conventions

### Frontend Styling

- Use the [Style Guide](./style-guide/index.md) as the canonical reference for the frontend
  components, behaviours, and icons. Its [Colors](./style-guide/colors.md) page is the guide for
  color selection and semantic usage.
- Follow the [Naming](./style-guide/naming.md) rules. Project blocks are `endurance-{block}`,
  elements are `endurance-{block}-{element}`, and modifiers, states and helpers are the global
  `is-*`/`has-*` classes written next to the block. Never prefix a modifier with `endurance-`.
- Keep EnduranceTrio palette tokens in
  `endurancetrio-app/src/main/resources/webpack/src/scss/utilities/endurancetrio-variables.scss`.
- Keep Bulma utility customization in
  `endurancetrio-app/src/main/resources/webpack/src/scss/utilities/endurance-bulma-utilities.scss`.
- Import the local Bulma utilities wrapper when a stylesheet needs configured members from
  `bulma/sass/utilities`.
- Import Bulma modules directly when the needed Sass members are outside that wrapper, such as
  `css-variables`, `mixins`, `extends`, or element/component styles.
- Name project CSS custom properties `--bulma-endurance-{block}-{property}` (registered with
  `cv.register-vars`) and project Sass variables `$endurance-{block}-{property}`. Keep third-party
  namespaces (Klaro, bulma-switch-control) intact.

### Messages and Accessibility Text

User-facing text lives in two message bundles, and both must always change together:

| File                                                          | Locale            |
|---------------------------------------------------------------|-------------------|
| `endurancetrio-app/src/main/resources/messages.properties`    | default (English) |
| `endurancetrio-app/src/main/resources/messages_pt.properties` | Portuguese        |

- **Keys are namespaced by owner.** Text specific to a page lives under `page.{page}.*`
  (`page.athlete.profile.*`, `page.event.results.*`). Text shared by several pages lives under a
  component or domain namespace (`navbar.*`, `pagination.*`, `sport.*`, `distance.type.*`).
- **Visible and accessible text use different sub-namespaces.** `<namespace>.label.*` is rendered
  on screen; `<namespace>.a11y.*` never is. The `a11y` namespace holds the text used for
  `aria-label`, `alt` and `title`, so it is obvious that changing one of those keys cannot change
  the visible layout.
- **Never hard-code an English accessible name.** `aria-label="close"` renders untranslated on
  the Portuguese site. Add an `a11y` key and bind it instead.
- **Order keys alphabetically inside their namespace group**, and keep the `#` group comments, so
  a diff shows where a new key belongs.
- **Both bundles always change together.** There is no fallback that surfaces a missing
  translation: the raw key is rendered instead. `MessagesBundleTest` fails when the key sets
  diverge or a value is blank.
- **Read the bundle from Thymeleaf**, never from a literal:
  `data-th-text="#{page.athlete.profile.results.title}"`, or the message expression inside
  `data-th-attr`, for example
  `data-th-attr="aria-label=#{page.athlete.profile.results.a11y.splits}"`. Use
  `#messages.msg('key', arg)` when the text takes arguments.
- **Fragments that render inline SVG accept the accessible name as a parameter**, for example
  `~{fragments/svg :: mdi-face-man(label=${#messages.msg('page.athlete.profile.a11y.male-icon')})}`.
  `data-th-replace` discards the attributes of the replaced element, so an `alt` written on the
  `<img>` never reaches the browser and the SVG needs its own `role="img"` and `aria-label`.

### Data Transfer Objects (DTOs)

Every type declared in a `*.dto` package carries the `DTO` suffix. This is a hard rule and applies to
records, interfaces, enums and sealed-hierarchy variants alike, not just to the outer wrapper object.

- Name DTOs after their role, for example `RaceResultsDTO`, `IndividualResultDTO` and `ResultsDTO`.
- When a sealed hierarchy models several result variants, give each variant the suffix too, for
  example `IndividualRaceResultsDTO` and `EmptyRaceResultsDTO`.
- If the natural name is already taken by an outer wrapper, choose a distinct name for the inner type
  rather than dropping the suffix. The sealed interface is `ResultsDTO`, not `RaceResultsDTO`,
  because `RaceResultsDTO` is the wrapper returned by the service.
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
    - Annotate with `@EnduranceTrioWebController`.
    - Naming: `EntityWebController` (e.g., `UserWebController`).

```java
@EnduranceTrioWebController
public class UserWebController {
  /* Thymeleaf views */
}
```

##### Web Layer Endpoint Method Ordering

To make a controller easy to navigate, endpoint methods must use one deterministic route order.
This rule applies equally to REST controllers and web/Thymeleaf controllers; it does not depend on
whether a project renders an OpenAPI page.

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

1. **Placement**: All private methods must be placed **after** all public methods of the class.
2. **Ordering**: Private methods must be ordered **alphabetically by their method name**. This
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

#### Historical Reference Entities

Entities that exist solely to map database tables for historical data (not used in application
logic) must be documented as such in their Javadoc:

```java
/**
 * Historical reference entity that documents the {@code old_table} table schema.
 * <p>
 * This entity exists solely to map the database table for historical data storage.
 * It is NOT used in application code.
 * <p>
 * Do NOT import or reference this entity in business logic.
 */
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
    url: jdbc:h2:mem:dev_endurancetrio_community;MODE=PostgreSQL;DATABASE_TO_LOWER=TRUE;COLLATION=und
    username: user
    password: password
```

> `username` appears before the alphabetically-earlier `password` because they form a credentials
> pair.

## Testing

This section documents the testing standards, conventions, and practices for the project. All tests
must comply with these rules.

### Testing Approach

Most tests are **pure unit tests** — fast, isolated, and requiring no Spring context. There are
three categories, plus one exception for behaviour that only a Spring context can verify:

| Category                  | Description                                                                 | Framework                                |
|---------------------------|-----------------------------------------------------------------------------|------------------------------------------|
| **Plain POJO tests**      | Entities, DTOs, responses — verify constructors, accessors, `toString`      | JUnit 5 only                             |
| **Mockito-based tests**   | Services, mappers — mock dependencies to isolate the class under test       | JUnit 5 + Mockito                        |
| **Bean Validation tests** | Custom validation annotations — programmatic `Validator` setup              | JUnit 5 + Jakarta Validation             |
| **Spring slice tests**    | Behaviour that depends on the real Spring wiring (e.g., the security chain) | Spring Test slices (`@WebMvcTest`, etc.) |

Spring slice tests are the only tests that load an application context. They are limited to
slices, never full `@SpringBootTest` (apart from the existing application smoke test), and they
must follow the rules in [Spring Context Slice Tests](#spring-context-slice-tests).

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

Spring slice tests add the slice annotation name between the class name and `Test`:

```
{ClassUnderTest}{Slice}Test.java
```

Examples of the pattern (the second one is illustrative):

| Test Class                    | Tests Class         | Slice          |
|-------------------------------|---------------------|----------------|
| `AppSecurityConfigWebMvcTest` | `AppSecurityConfig` | `@WebMvcTest`  |
| `RouteRepositoryDataJpaTest`  | `RouteRepository`   | `@DataJpaTest` |

Pure unit tests never carry a slice suffix, so the suffix alone tells a reader whether a test starts
a Spring context. The existing `EnduranceTrioApplicationTest` (a full `@SpringBootTest` smoke test)
keeps its name.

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

Pure Mockito cannot show which requests the real `SecurityFilterChain` permits, because that
depends on the Spring Security wiring. Such behaviour is tested with a Spring slice test instead;
see [Spring Context Slice Tests](#spring-context-slice-tests).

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
`mock(HttpSecurity.class, RETURNS_SELF)` for the fluent `HttpSecurity` API. These tests cover
construction and bean wiring only. Request-matching rules (for example, which paths and HTTP
methods are public) are covered by `AppSecurityConfigWebMvcTest`, a Spring slice test.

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
(PostgreSQL compatibility mode) with Flyway pointing to `h2` migration scripts. Spring-context tests
activate it with `@ActiveProfiles("test")`: `EnduranceTrioApplicationTest` and
`AppSecurityConfigWebMvcTest`. Pure unit tests do not use it.

```yaml
spring:
  datasource:
    driver-class-name: org.h2.Driver
    url: jdbc:h2:mem:dev_endurancetrio_community;MODE=PostgreSQL;DATABASE_TO_LOWER=TRUE;COLLATION=und
    username: user
    password: password
  flyway:
    baseline-on-migrate: true
    baseline-version: 0
    enabled: true
    locations:
      - classpath:db/migration/ddl/h2
      - classpath:db/migration/dml/h2
    schemas: endurancetrio_hub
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
- `push` of tags matching `community-v*`
- `workflow_dispatch` (manual run)

It runs two jobs:

- `build-and-test` — executes `./mvnw -B verify javadoc:aggregate` and then `npm run format:check`
  from `endurancetrio-app/src/main/resources/webpack/` using the Node/npm installed by
  `frontend-maven-plugin` in `endurancetrio-app/target/node` (no `actions/setup-node` or
  second `npm ci`) as well as the optional SonarQube Cloud analysis
- `migrations` — runs `PostgresMigrationTest` against a PostgreSQL service container

Both jobs are gated at job level by the `PR_VERIFY` repository configuration variable on pull
request runs: when `vars.PR_VERIFY == 'true'` the jobs run; when the variable is unset or has any
other value, both PR jobs are skipped. Tag pushes and manual dispatches always run both jobs,
regardless of `PR_VERIFY`.

To set the variable in the EnduranceTrio repository settings,
go to **Settings > Secrets and variables > Actions > Variables** and create (or update) a repository
variable named `PR_VERIFY` with the value `true`.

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
  ET_POSTGRES_TEST_SCHEMA=endurancetrio_hub \
  ET_POSTGRES_TEST_OUT_OF_ORDER=true \
  ./mvnw -B -pl endurancetrio-data test -Dtest=PostgresMigrationTest
```

When any of the required `ET_POSTGRES_TEST_*` variables is missing or blank, the test is skipped so
the default local build remains H2-only.

### Test Data

JPA and end-to-end tests run against the H2 database populated by the Flyway DML scripts in
`db/migration/dml/h2/`. That seed is the only source of shared test data.

- **No SQL fixtures.** Do not add `@Sql` annotations or SQL scripts under `src/test/resources`.
  Existing SQL fixtures are removed when the H2 seed is completed.
- **Read seeded data through repositories.** Load the rows a test needs through repository methods,
  and derive expected values in Java from the loaded entities. Do not hard-code IDs, counts or names
  from the seed.
- **Persist data in Java when the seed lacks it.** When a scenario needs data the seed does not
  provide, such as several articles for one author or an unpublished article, create the entities in
  the test and persist them through repositories inside the `@DataJpaTest` transaction. The
  transaction rolls back, so the data never persists beyond the test.
- **Seed changes are reviewed against the tests.** A new H2 DML script can change the outcome of
  tests that count or order seeded rows. Review those tests in the same change.

### Spring Context Slice Tests

Spring slice tests load only the part of the context needed for the behaviour under test. The
following starters are declared in `endurancetrio-app/pom.xml`:

- `spring-boot-starter-webmvc-test` — `@WebMvcTest` + `MockMvc` (used by
  `AppSecurityConfigWebMvcTest`)
- `spring-boot-starter-security-test` — Security-aware test utilities (e.g., `@WithMockUser`,
  `RequestPostProcessor`)
- `spring-boot-starter-actuator-test` — Actuator endpoint testing

Use a slice test only when pure Mockito cannot verify the behaviour, such as request-matching rules
of a `SecurityFilterChain`. When writing one:

1. Name it `{ClassUnderTest}{Slice}Test` (see [Test Class Naming](#test-class-naming)).
2. Use `@ActiveProfiles("test")` to activate the H2/Flyway configuration.
3. Prefer a slice (`@WebMvcTest`, `@DataJpaTest`) over full `@SpringBootTest`.
4. Do **not** use `@MockBean`. Declare collaborators as `@Bean` methods that return Mockito mocks,
   in a nested `@SpringBootConfiguration` class (see the example below).
5. Declare a nested `@SpringBootConfiguration` class inside the test. Without it, the slice searches
   upward and loads `EnduranceTrioApplication`, whose `@EnableJpaRepositories` and `@EntityScan`
   require a JPA context that a web slice does not provide.
6. Use `@WebMvcTest(useDefaultFilters = false)` and `@Import` the classes under test. The default
   filters also load every `@ControllerAdvice` and `@Controller`, which pull in unrelated services
   such as `MessageService` and `AppProperties`.
7. Add a `@TestMethodOrder(MethodOrderer.OrderAnnotation.class)` + `@Order(N)` only when test
   ordering is explicitly required.

```java
@WebMvcTest(useDefaultFilters = false)
@ActiveProfiles("test")
class AppSecurityConfigWebMvcTest {

  @Autowired
  private MockMvc mockMvc;

  @Test
  void headOnPublicPageShouldBeAllowed() throws Exception {
    mockMvc.perform(head("/en/"))
        .andExpect(status().isOk());
  }

  @RestController
  static class PublicPageTestController {

    @GetMapping("/{language:en|pt}/")
    String home() {
      return "home";
    }
  }

  @SpringBootConfiguration
  @Import({AppSecurityConfig.class, PublicPageTestController.class})
  static class TestApplication {

    @Bean
    EnduranceTrioAuthProvider enduranceTrioAuthProvider() {
      return mock(EnduranceTrioAuthProvider.class);
    }

    @Bean
    EnduranceTrioAuthEntryPoint enduranceTrioAuthEntryPoint() {
      return mock(EnduranceTrioAuthEntryPoint.class);
    }
  }
}
```

## Programmatic Version Management

Community releases are versioned independently of any integrated repositories (such as the
[`endurancetrio-community`](https://github.com/EnduranceCode/endurancetrio-community) repository).
Merging integrated repositories into Community does not automatically warrant a Community version
bump. The version is only incremented when the impact of changes (integrations, Community-specific
features, fixes) justifies a new release.

### Version Update

The project provides the `set-version.sh` script to update the version across **both** the Maven
POM files and the frontend npm files (`package.json` and `package-lock.json`). Replace the
placeholder in the command below and execute it:

```shell
./set-version.sh {VERSION_NUMBER}
```

> **Placeholder Definition**
>
> + **{VERSION_NUMBER}** : The new Semantic Version number to be applied across all Maven modules
>   and the frontend `package.json` and `package-lock.json`. The `-SNAPSHOT` suffix (if present) is
>   automatically stripped for the npm files, since npm does not use Maven snapshot conventions.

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
branch first, then pushes `community-v{VERSION_NUMBER}` if it exists locally and its commit is an
ancestor of the branch:

```shell
./set-version.sh {VERSION_NUMBER} --commit --tag --push
```

Additional options:

- `--dry-run` prints the planned actions without modifying any file or touching the remote.
- `--remote <name>` uses a remote other than `origin` (default: `origin`).
- `--tag-name <name>` overrides the tag name (default: `community-v<version>`).
- `--push-only` skips version update, commit, and tag creation and only publishes the branch and
  tag to `<remote>`. This is intended for publishing an already-created tag to a fork (such as
  the `organization` remote) after that fork has been synced with `origin`:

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

> **Note:** When using the manual Maven commands, remember to also update the `"version"` field
> in both `endurancetrio-app/src/main/resources/webpack/package.json` and
> `endurancetrio-app/src/main/resources/webpack/package-lock.json` to match.

### Version Tagging

All releases must be tagged using **annotated** tags (created with the `-a` flag) following
the pattern:

    community-vX.Y.Z

> ***X*** : Major version number
>
> ***Y*** : Minor version number
>
> ***Z*** : Patch version number

For example, version `1.0.0` is tagged as `community-v1.0.0`.

`./set-version.sh {VERSION_NUMBER} --commit --tag` performs the two steps below automatically. To do
them manually, create an annotated tag with a release message:

```shell
git tag -a community-vX.Y.Z -m "vX.Y.Z"
```

Push the tag to the remote repository:

```shell
git push origin community-vX.Y.Z
```

### Tag Rules

- Tags are immutable
- Tags represent released state only
- Tags are the ONLY safe merge anchors for integration merges
- Namespacing avoids tag collisions between integrated repositories (e.g., `tracker-vX.Y.Z`
  tags in the Tracker repo)

### Release publication

Code and release tags are pushed to `origin` (`EnduranceCode/endurancetrio-community`). GitHub
releases, their bodies and the published Docker images come from the organization repository
`endurancetrio/endurancetrio-community` (remote `organization`); see
[AGENTS.md](../AGENTS.md#community-release-topology-dual-repo) for the dual-repo topology.

The `organization` remote is publish-only: code flows from `origin` to `organization`, never
the other way. Do not pull, fetch or merge from it — plain `git pull` uses `origin/master`.

When a release is published, `.github/workflows/publish-image.yml` validates that the tag matches
`community-vX.Y.Z` and that its commit is on `master`, then refuses to overwrite an already
published image tag before building and pushing the image. The build runs `./mvnw -B verify` so the
image is only published from a tree that passes the tests and the JaCoCo coverage gate. Manual
`workflow_dispatch` runs build a `sha-<sha>-<suffix>` staging tag on the same immutable-tag rule.

Release notes are archived in [`docs/release-notes/`](release-notes) as `vX.Y.Z.md`. Each file is
the verbatim body of the GitHub release published on the organization repository, which is the
source of truth. See [Repository and Release Topology](#repository-and-release-topology).

## Updating Webpack Dependencies

The frontend's npm packages are declared in `package.json` and resolved versions are pinned in
`package-lock.json`, both under `endurancetrio-app/src/main/resources/webpack/`. Runtime libraries
live in `dependencies`; build, linting and bundling tooling lives in `devDependencies`. Versions
use caret ranges (`^`).

The Maven build installs the toolchain and runs `npm ci` against `package-lock.json`, so the lock
file must always match `package.json`. Keep the two files in sync and commit them together; never
hand-edit `package-lock.json`.

### Checking for outdated packages

From the webpack project directory:

```shell
cd endurancetrio-app/src/main/resources/webpack
npm outdated
```

The output lists, for each package, the *current* version, the *wanted* version (newest allowed by
the range declared in `package.json`) and the *latest* version (newest published). If `latest` is
beyond `wanted`, the declared range must change to pick it up.

### Updating within the declared ranges

```shell
npm update
```

Upgrades installed packages to the newest versions allowed by the existing caret ranges and rewrites
`package-lock.json`. `package.json` is left unchanged. Use this for routine patch and minor
upkeep.

### Bumping a major version

When `npm outdated` shows `latest` beyond `wanted`, install the target version explicitly. Use
`--save-dev` for tooling (everything under `devDependencies`) and `--save` for runtime libraries
(`bulma`, `klaro`):

```shell
npm install --save-dev {PACKAGE}@latest
npm install {PACKAGE}@latest
```

> **Placeholder Definition**
>
> + **{PACKAGE}** : The name of the npm package to update (optionally pinned to a target version,
>   e.g. `webpack@5.106.2`)

This rewrites both `package.json` (new range) and `package-lock.json`. Review the resulting diff
and group related upgrades into focused commits.

### Verifying the update

From the webpack project directory:

```shell
npm run format
npm run format:check
npm run build:prod
```

- `npm run format` runs Prettier and ESLint, including HTML templates; fix any reported errors before proceeding.
- `npm run format:check` performs the same checks without rewriting files, so it is safe to run as a final gate.
- `npm run build:prod` (or `build:dev` to keep source maps) confirms webpack and its loaders
  still compile.

Then, from the repository root, run the full build:

```shell
./mvnw clean install
```

The Maven build executes `npm ci` from the committed lock file. A failure here means the lock file
was not regenerated after the `package.json` change and must be rebuilt.

### Reviewing dependency install scripts

Starting with npm 11.16, npm tracks which dependencies are allowed to run install-time lifecycle
scripts (`install`, `postinstall`, ...) and records the decision in an `allowScripts` map in
`package.json`. Any dependency whose script is not yet covered by this map is reported during
install:

```shell
npm install-scripts ls
```

On npm 11 (the version pinned in the root `pom.xml`) this is advisory and the install still
succeeds; npm 12 will block unreviewed scripts by default. Review the pending packages and record
an explicit decision so future installs do not depend on that default:

```shell
npm install-scripts approve {PACKAGE}
npm install-scripts deny {PACKAGE}
```

> **Placeholder Definition**
>
> + **{PACKAGE}** : The name of the npm package whose install script is being reviewed (e.g.
>   `@parcel/watcher`)

`approve` records `"true"` (the script is allowed to run); `deny` records `"false"` (the script is
skipped). Denying is appropriate for packages whose script is never needed by this project, such as
`@parcel/watcher` (an optional dependency of `sass` used only by the Sass CLI watch mode). Use
`npm install-scripts prune` to remove entries that no longer match an installed package with an
install script.

The Maven build uses the pinned npm version, so the same policy applies to `npm ci` in CI. Commit
the `package.json` change together with any other dependency update.

### Committing

Commit both files in a single commit:

- `endurancetrio-app/src/main/resources/webpack/package.json`
- `endurancetrio-app/src/main/resources/webpack/package-lock.json`

Follow the commit message conventions in [`AGENTS.md`](../AGENTS.md): capitalized, imperative
subject of at most 50 characters with no period, e.g. `Update frontend dependencies`.

> **Note:**
>
> The Node and npm versions used by the build are pinned by `node.version` and `npm.version` in the
> root `pom.xml` and installed by `frontend-maven-plugin`. Upgrading that toolchain is a separate
> task from updating npm dependencies and is not part of a routine dependency update.

## Building Custom Images with Workflow Dispatch

The GitHub Actions workflow in `.github/workflows/publish-image.yml` builds and publishes Docker
images to `ghcr.io/endurancetrio/endurancetrio-community` from the **EnduranceTrio**
[organization repository](https://github.com/endurancetrio/endurancetrio-community).

This workflow authenticates to GHCR with two repository secrets:

- `GHCR_USERNAME`
- `GHCR_SECRET`

It supports two triggers:

| Trigger           | Image tag format        | Use case                         |
|-------------------|-------------------------|----------------------------------|
| Workflow dispatch | `sha-<commit>-<suffix>` | Staging builds, feature branches |
| Release           | `X.Y.Z` (e.g., `0.4.0`) | Production releases              |

### How to trigger a manual build for staging

1. Go to the **Actions** tab of the `endurancetrio/endurancetrio-community` repository on GitHub:
   `https://github.com/endurancetrio/endurancetrio-community/actions`

2. Select the **"Build and Publish Docker Image"** workflow from the left sidebar.

3. Click the **"Run workflow"** dropdown button.

4. Fill in the form:

   | Field          | Example value            | Description                                  |
   |----------------|--------------------------|----------------------------------------------|
   | **Branch**     | `feature/my-new-feature` | The branch, tag, or commit SHA to build from |
   | **Tag suffix** | `stg-my-new-feature`     | A short identifier appended to the image tag |

5. Click **"Run workflow"**.

The workflow checks out the specified branch, builds the application with Maven, builds the
Docker image, and pushes it to GHCR.

The resulting image tag will be:

```text
ghcr.io/endurancetrio/endurancetrio-community:sha-<7-char-commit-hash>-stg-my-new-feature
```

### Deploying the built image

Update the `.env` file on the server:

```shell
STG_VERSION=sha-abc1234-stg-my-new-feature
```

Then redeploy the staging container:

```shell
docker compose -p endurancetrio-community up -d stg-endurancetrio-community
```

### Package Visibility

Container images published to GHCR from forked repositories default to **private** visibility,
even when the source repository is public. This is a known GHCR behavior for forks.

To make a newly published image accessible, the package's visibility must be changed to **public**
via the GitHub web UI. This is a **one-time** operation per package - once set, all future versions
pushed under the same package name inherit the public visibility.

**Procedure:**

1. Navigate to the organization's packages page:
   `https://github.com/orgs/endurancetrio/packages?repo_name=endurancetrio-community`

2. Click on the **`endurancetrio-community`** container package.

3. Click **Package settings** in the right sidebar.

4. In the **Danger Zone** section, click **Change visibility**, select **Public**, confirm
   by typing the package name, then click **"I understand the consequences, change package
   visibility"**.

> **Warning:** Once a package is made public, it cannot be reverted to private.

> **Note:** There is currently no API endpoint to change GHCR package visibility programmatically
> ([GitHub Community Discussion #22009][ghcr-visibility-discussion]). > The web UI is the only
> method available.

[ghcr-visibility-discussion]: https://github.com/orgs/community/discussions/22009

### GHCR credentials setup and renewal

#### First-time setup

1. Sign in to GitHub with an account that has permission to publish packages to the
   **EnduranceTrio** organization namespace.
2. Open **Settings -> Developer settings -> Personal access tokens -> Fine-grained tokens**.
3. Create a token with these settings:
   - **Resource owner:** the account creating the token
   - **Repository access:** `Only select repositories`
   - **Selected repository:** `endurancetrio/endurancetrio-community`
   - **Repository permissions:** `Packages: Read and write`
4. Set an expiration date according to your security policy.
5. Generate the token and copy it immediately (GitHub does not show it again).

Then configure repository secrets in `endurancetrio/endurancetrio-community`:

1. Open **Settings -> Secrets and variables -> Actions -> Repository secrets**.
2. Create/update `GHCR_USERNAME` with the GitHub username of the account that owns the token.
3. Create/update `GHCR_SECRET` with the generated token value.

#### Renewal procedure (token expiration/rotation)

When the token expires (or must be rotated):

1. Sign in to the account that owns the currently configured token.
2. Open **Settings -> Developer settings -> Personal access tokens -> Fine-grained tokens**.
3. Regenerate the existing token or create a replacement with the same permissions.
4. In `endurancetrio/endurancetrio-community`, update the `GHCR_SECRET` repository secret.
5. Keep `GHCR_USERNAME` aligned with the token owner username.
6. Trigger the workflow manually to validate credentials.

#### Quick validation

After setting or rotating secrets, run a manual workflow dispatch and confirm these steps pass:

- `Log in to GHCR`
- `Build and push Docker image`

If login fails with `unauthorized`/`denied`, verify token scope and organization membership.

For broader deployment validation (health checks, logs, rollback flow), follow
[`docs/deployment.md`](./deployment.md).

## SonarQube Cloud Configuration

The **EnduranceTrio** project uses [SonarQube Cloud](https://sonarcloud.io/) for continuous code quality
inspection. The repository is linked to SonarQube Cloud via the GitHub App integration, which
automatically decorates pull requests with analysis results.

The project uses **CI-based analysis** through the `build-and-test` job in
[`.github/workflows/verify.yml`](../.github/workflows/verify.yml). **Automatic Analysis is
disabled** in SonarQube Cloud because both analysis methods conflict; if it is re-enabled, CI
analyses fail.

### Workflow Triggers and `PR_VERIFY`

The SonarQube Cloud analysis runs as part of the existing verification workflow, which keeps its
existing triggers:

- `pull_request` to `master`
- `push` of `community-v*` tags
- manual `workflow_dispatch`

The `build-and-test` job is gated by the `PR_VERIFY` repository variable and is skipped on pull
requests unless `vars.PR_VERIFY == 'true'`. Tag pushes and manual dispatches run regardless of
`PR_VERIFY`. The job also runs the frontend `npm run format:check` after the build. For SonarQube
Cloud it runs two Maven steps. First, `./mvnw -B verify javadoc:aggregate` builds, tests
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

On `community-v*` tag pushes the scanner logs a warning that the Git reference is a tag rather than
a branch and does not configure a branch or pull request automatically; the analysis is attributed
to the project's default branch (`master`).

### Repository Configuration

The following configuration is in place for the project:

1. **`pom.xml`** — the root POM defines the SonarQube Cloud analysis properties and pins the
   SonarScanner for Maven plugin version (`sonar-maven-plugin.version`):
    - `sonar.organization` — the SonarQube Cloud organization (`endurancecode`)
    - `sonar.projectKey` — `endurancecode_endurancetrio-community`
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
[SonarQube Cloud dashboard](https://sonarcloud.io/project/overview?id=endurancecode_endurancetrio-community).

## Security Scanning

The **EnduranceTrio** repository uses a free security scanning stack coordinated by
[`.github/workflows/security.yml`](../.github/workflows/security.yml), with Maven dependency graph
submission in
[`.github/workflows/dependency-submission.yml`](../.github/workflows/dependency-submission.yml).
SonarQube Cloud analysis is handled by the `build-and-test` job in
[`.github/workflows/verify.yml`](../.github/workflows/verify.yml); the security tools upload SARIF
results to GitHub code scanning only.

### Workflow Triggers and `PR_VERIFY`

The `Security` workflow runs on:

- `pull_request` to `master`
- `push` of `community-v*` tags
- a weekly schedule at Saturday 03:00 UTC (`cron: '0 3 * * 6'`)
- manual `workflow_dispatch`

Jobs that run on pull requests (`codeql`, `dependency-review` and `trivy`) are gated by the
`PR_VERIFY` repository variable and are skipped unless `vars.PR_VERIFY == 'true'`. Tag pushes, the
scheduled run and manual dispatches run their applicable jobs regardless of `PR_VERIFY`.

### Jobs and Tools

| Job                 | Trigger                                   | Tool and purpose                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    |
|---------------------|-------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `codeql`            | Every event (PR gated by `PR_VERIFY`)     | GitHub CodeQL Java/Kotlin static analysis with a manual Maven build; uploads SARIF to GitHub code scanning without failing on findings.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| `dependency-review` | Pull requests only (gated by `PR_VERIFY`) | GitHub Dependency Review; fails when a pull request introduces a `HIGH` or `CRITICAL` vulnerable dependency.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| `trivy`             | Every event (PR gated by `PR_VERIFY`)     | Trivy filesystem and configuration scan (`misconfig,secret`, `trivy-fs` SARIF category) on every event. Two application dependency passes scan the packaged `endurancetrio-app/target` fat JAR: a gating pass (`HIGH`/`CRITICAL` fixed findings only) that can fail the job, and a non-gating reporting pass (all severities, including unfixed findings) uploaded as the `trivy-deps` SARIF category. On `community-v*` tags, the weekly schedule and `workflow_dispatch`, the Docker image is built and scanned the same way with a gating pass and a reporting pass uploaded as `trivy-image`. The job runs `./mvnw -DskipTests -Djacoco.skip=true install` first so the fat JAR and local Maven cache are available to the scans. |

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
docker build -t endurancetrio-community:local .
trivy image --severity HIGH,CRITICAL --ignore-unfixed endurancetrio-community:local
trivy image --ignore-unfixed=false endurancetrio-community:local
```
