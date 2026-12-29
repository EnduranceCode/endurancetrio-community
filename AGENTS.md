# EnduranceTrio — Agent Guide

## Quick start

```shell
cp endurancetrio-app/src/main/resources/template-secrets.yaml \
   endurancetrio-app/src/main/resources/application-secrets.yaml
./launch-app.sh   # builds with -Dfrontend.build.script=build:dev, runs with local profile on port 8080
```

PostgreSQL must be running with database `dev_endurancetrio_community` (schema `endurancetrio_hub`)
and the credentials filled in `application-secrets.yaml`. Activate the initial account on first
start via `FIRST_OWNER` + `FIRST_HASH` env vars.

IntelliJ: `.run/EnduranceTrioApplication.run.xml` (Temurin 25, local profile, pre-launch frontend build).

## Build & test

- `./mvnw clean install` — full build (all 3 modules, automatically generates frontend assets)
- `./mvnw verify` — builds, runs all tests and enforces the JaCoCo coverage check;
  `./mvnw verify javadoc:aggregate` also validates Javadoc
- `./mvnw test` — all tests; `./mvnw test -pl endurancetrio-business` — single module;
  `./mvnw -pl endurancetrio-business test -Dtest=RouteServiceMainTest` — single test class
- Tests use H2 in PostgreSQL-compatibility mode (H2-specific Flyway migrations). No external DB.
- `./mvnw verify org.sonarsource.scanner.maven:sonar-maven-plugin:sonar
  -Dsonar.projectKey=endurancecode_endurancetrio-community` — manual SonarQube Cloud analysis
- `./set-version.sh X.Y.Z` — update all module and frontend package versions (`--commit --tag
  --push` optional); manual fallback `./mvnw versions:set -DnewVersion=X.Y.Z`, then
  `versions:commit` or `versions:revert`
- CI: `.github/workflows/verify.yml` runs `./mvnw -B verify javadoc:aggregate` and the frontend
  `npm run format:check` (`build-and-test`), plus the PostgreSQL `migrations` job, on PRs gated by
  `PR_VERIFY`, on `community-v*` tags and `workflow_dispatch`; the SonarQube Cloud step additionally
  requires `SONAR_ENABLED == 'true'`
- `.github/workflows/dependency-submission.yml` submits the resolved Maven dependency graph for
  same-repository PR heads (gated by `PR_VERIFY`) and every `master` push so `dependency-review` in
  `.github/workflows/security.yml` compares resolved snapshots; `dependency-review` retries on
  snapshot warnings because submission and review are separate workflows

## Architecture

Spring Boot 4 / Java 25 multi-module Maven project: Thymeleaf website and REST API for the
EnduranceTrio endurance sports hub, with API key auth.

Three Maven modules in dependency order `endurancetrio-data` (JPA entities, repositories, Flyway
migrations) → `endurancetrio-business` (services, DTOs, mappers, validators) → `endurancetrio-app`
(Spring Boot, web and REST controllers, security, config, frontend). Only `endurancetrio-app`
produces an executable JAR.

Entrypoint: `com.endurancetrio.app.EnduranceTrioApplication` (port 8080; scans
`com.endurancetrio`, `@EntityScan` + `@EnableJpaRepositories` on `com.endurancetrio.data`;
Thymeleaf + REST API).

## Key conventions

- Controller pattern: `DomainAPI` interface (OpenAPI annotations) → `DomainRestController` impl
  (with `@EnduranceTrioRestController`)
- API controllers use `@EnduranceTrioRestController` for REST endpoints
- Web controllers: `@EnduranceTrioWebController` for Thymeleaf views
- Exception handlers: `EnduranceTrioExceptionHandlerAuth` handles authentication/authorization
  failures globally; `EnduranceTrioExceptionHandlerAPI` handles `@EnduranceTrioRestController`
  exceptions; `EnduranceTrioExceptionHandlerWeb` handles `@EnduranceTrioWebController` views
- Service pattern: `interface ThingService` → `class ThingServiceMain` (not `Impl`)
- Method order in services: CRUD (CREATE → READ → UPDATE → DELETE → UTILITY), then alphabetical
- Method order in controllers: endpoints ordered by route path (root first, static segments before
  parameterized ones, shorter before descendants), then by HTTP verb (GET → POST → PUT → PATCH →
  DELETE); private helpers after all endpoints, alphabetically. See
  [`docs/development.md`](docs/development.md#web-layer-endpoint-method-ordering)
- Private methods in classes: placed after all public methods, ordered alphabetically by name
- Private inner types (classes, records, enums, interfaces): placed after all methods, ordered
  alphabetically by name
- Entity base classes: `BaseEntity<T>` (id, equals, hashCode), `AuditableEntity` (version,
  createdAt, updatedAt)
- DTO naming: every type in a `*.dto` package carries the `DTO` suffix (e.g. `RouteDTO`,
  `RouteMetricsDTO`, `DeviceTelemetryDTO`); the exception is `dto.geojson`, whose types keep the
  GeoJSON names (`Feature`, `Geometry`, `PointGeometry`, `LineStringGeometry`, `RouteProperty` and
  `RouteSegmentProperty`)
- Flyway: `V<yyyymmdd>.<seq>__description.sql` in
  `endurancetrio-data/src/main/resources/db/migration/{ddl,dml}/{h2,postgres}/`. Schema
  `endurancetrio_hub`, baseline version `0`; DDL and DML scripts are duplicated per database, and
  every new migration must be added to both `h2` and `postgres` directories. PostgreSQL DML is
  tracker-owned; community data is not a Flyway migration of this application.
- DB naming: snake_case, plural table names, constraint prefixes (`pk_`, `fk_`, `uk_`, `chk_`,
  `idx_`, `seq_`)
- Historical reference entities: `AgeGroup` and `ParaClass` under `competitor.model.entity` exist
  solely to document their database table schemas for historical data storage. They are NOT used in
  application code. The active counterparts are the enums in `competitor.model.enumerator`, stored
  as VARCHAR columns in result tables.
- Config files (`*.yaml`, `*.properties`): keys ordered alphabetically (root-level and nested).
  See [`docs/development.md`](docs/development.md#configuration-file-key-ordering)
- Javadoc HTML: must use valid HTML — no self-closing tags (e.g., `<a href="..." />`), no stray
  closing tags. Verify with `mvn javadoc:aggregate`

## Testing

- Tests use H2 in PostgreSQL compatibility mode
  (`jdbc:h2:mem:dev_endurancetrio_community;MODE=PostgreSQL;DATABASE_TO_LOWER=TRUE;COLLATION=und`)
- Test config: `endurancetrio-app/src/test/resources/application-test.yaml`
- Business tests use `@ExtendWith(MockitoExtension.class)` (pure Mockito, no Spring context)
- Flyway migrations for H2 are in `db/migration/ddl/h2` and `db/migration/dml/h2`
- The H2 seed under `db/migration/dml/h2` is a test fixture, not a mirror of the deployed data. It
  is extended only for the pending 1988/1989 work (the `port-postgres-dml-to-h2` skill applies
  there) and is frozen afterward; never add new community data to it.
- Tests do NOT require PostgreSQL — H2 is fully self-contained. `PostgresMigrationTest` runs only
  when the `ET_POSTGRES_TEST_*` environment variables are set (the CI `migrations` job); otherwise
  it is skipped
- JPA and E2E tests use the H2 seed data or entities persisted in Java inside the test transaction.
  Never add `@Sql` fixtures or SQL scripts under `src/test/resources`. See
  [`docs/development.md`](docs/development.md#test-data)
- App-module tests are pure Mockito unless a behaviour can only be verified with the real Spring
  wiring (e.g., `SecurityFilterChain` request rules). Those are Spring slice tests named
  `{ClassUnderTest}{Slice}Test` (e.g., `AppSecurityConfigWebMvcTest`), use
  `@ActiveProfiles("test")`, and declare collaborators with `@Bean` mocks, never `@MockBean`
- Full testing conventions documented in [`docs/development.md#testing`](docs/development.md#testing);
  slice test rules
  in [`docs/development.md#spring-context-slice-tests`](docs/development.md#spring-context-slice-tests)

## Tracker integration (dual-repo)

The tracker domain is the Java packages under
`endurancetrio-*/src/{main,test}/java/com/endurancetrio/{app,business,data}/tracker/**` in ANY
module (app, business, data), plus the Flyway scripts under
`db/migration/{ddl,dml}/{h2,postgres}/` that target tracker-domain tables/entities (e.g. route,
telemetry-management). It is developed in
[`endurancetrio-tracker`](https://github.com/EnduranceCode/endurancetrio-tracker) and incorporated
into this repository via a `tracker-vX.Y.Z` tag `git merge` (see
[`docs/tracker-integration.md`](docs/tracker-integration.md)); the `tracker` remote is
pre-configured. Code flows one way: Tracker → Community. Community-owned Flyway scripts are DDL
only. Community data lives in the private `endurancetrio-data-workbench` repository and reaches a
deployed database through the private `endurancetrio-data-migrations` image. There is no
per-repository `issues/` staging folder.

Issues found in tracker-domain code or migrations are planned as `repo:tracker` items in the
planning repository and fixed in the tracker repository. Issues in community-owned code, migrations
or historical data are planned as `repo:community` items and fixed in this repository.

Shared dependency upgrades — Java, Spring Boot, Maven plugins and any dependency that also exists in
the tracker `pom.xml` — are made in the tracker first, released as a `tracker-vX.Y.Z` tag, and then
merged here (see [`docs/tracker-integration.md`](docs/tracker-integration.md)). A Flyway bump in
that baseline also moves the pinned engine of the private data-migrations image; plan that as a
separate `repo:workbench` item. The same applies to shared work that affects both projects: changes
to the shared `common` and `config` Java packages and their tests, and changes to the deployment
assets under `apache/` and `docker/`. Planning any of this work takes two linked issues: a
`repo:tracker` issue and a `repo:community` integration issue that depends on the tag.

## Community release topology (dual-repo)

- Source development repository: [`EnduranceCode/endurancetrio-community`](https://github.com/EnduranceCode/endurancetrio-community)
- Release and image publishing repository: [`endurancetrio/endurancetrio-community`](https://github.com/endurancetrio/endurancetrio-community)
- Deployment image: `ghcr.io/endurancetrio/endurancetrio-community`
- GHCR token/secret setup and rotation guide: [`docs/development.md`](docs/development.md#ghcr-credentials-setup-and-renewal)
- Code flows one way: `origin` → `organization`. Never pull, fetch or merge code from
  `organization`; plain `git pull` targets `origin/master`. The organization remote exists only to
  publish releases and images.
- Tags follow `community-vX.Y.Z` (X major, Y minor, Z patch) and must be **annotated**
  (`git tag -a community-vX.Y.Z -m "vX.Y.Z"`), then pushed with `git push origin community-vX.Y.Z`;
  example `community-v1.0.0`. Tags are immutable, represent released state only and are the only
  safe merge anchors for integration merges.

## Frontend

- Source: `endurancetrio-app/src/main/resources/webpack/` (JS, SCSS, ES modules with Webpack)
- CSS framework: Bulma. Import via `bulma/sass/utilities` wrapper at `scss/utilities/endurance-bulma-utilities.scss`
- Icon system: SVGs → CSS `mask-image` data URI classes (`.et-{name}`). Add icons in `icons.config.json`, then `npm run generate:icons` (runs automatically via `prebuild:*` hooks)
- `WEBPACK_OUTPUT_DIR` env var overrides output path (watch mode writes to `target/classes/static/`)
- Formatting: `npm run format` (ESLint + Prettier)
- Style guide: [`docs/style-guide/index.md`](docs/style-guide/index.md) documents the palette, the `endurance-*` components, the JS behaviours and the icons. Update the matching page when you add or change one of them.
- HTML: templates follow [`docs/style-guide/html.md`](docs/style-guide/html.md) (Code Guide rules adapted to Thymeleaf's `data-th-*` dialect). Run `npm run format:check` from `endurancetrio-app/src/main/resources/webpack/` before committing template changes.
- Naming: follow [`docs/style-guide/naming.md`](docs/style-guide/naming.md). Blocks are `endurance-{block}`, elements `endurance-{block}-{element}`, and modifiers/states are the global `is-*`/`has-*` classes written next to the block. Never prefix a modifier with `endurance-`.
- New SCSS partials must be `@forward`ed in `src/scss/style.scss` to be compiled. Some partials are currently commented out and not compiled (see the style guide's "Not currently enabled" list).
- Behaviours are `src/js/bulma-*.js` and `src/js/endurance-*.js` modules (plus `language-selector.js`): each exports an object with `init()`, called from `src/js/script.js`. Hooks are `data-*` attributes, not styling classes.
- Code adapted from third-party projects keeps the original licence notice in its file header and is listed in the style guide's "Third-Party Code" section.

## Authentication (API)

Dual-header scheme on `/api/**`:
- `ET-Owner: <account-name>`
- `Authorization: Bearer <api-key>`

API keys are bcrypt hashes (cost 12). First account via `FIRST_OWNER` + `FIRST_HASH` env vars.
Generate a key with `openssl rand -base64 32` and its hash with
`python3 -c "import bcrypt; print(bcrypt.hashpw('KEY'.encode('utf-8'), bcrypt.gensalt(rounds=12)).decode('utf-8'))"`.

All internal endpoints are under `/api/tracker/v1/`; the proxy strips the `/api` prefix for
external access. Swagger UI is at `/swagger-ui/index.html` (port 8080), with two groups:
`Tracker Domain (LOCAL)` and `Tracker Domain (PROD)`. Actuator endpoints exist at port 8080 but are
not public: `/actuator/**` is denied by the security chain (403). The container healthcheck probes
the public `/` endpoint instead.

## Configuration

| File                                | Purpose                                                                                    |
|-------------------------------------|--------------------------------------------------------------------------------------------|
| `application.yaml`                  | defaults (datasource, JPA, Flyway, port 8080)                                              |
| `application-{local,dev,prod}.yaml` | profile-specific overrides                                                                 |
| `application-secrets.yaml`          | credentials (gitignored, from `template-secrets.yaml`)                                     |
| `application-test.yaml`             | H2 in-memory DB for tests                                                                  |
| `pom.xml`                           | SonarQube Cloud organization, project key, host, exclusions and shared dependency versions |

Profiles: `local` (localhost PG, schema `endurancetrio_hub`), `dev`/`prod` (env-var PG via
`DB_URL`, `DB_USERNAME`, `DB_SECRET`), `test` (H2). Activate via
`-Dspring.profiles.active=local` or `-Dspring-boot.run.profiles=local`.

## Docker

- Image: `ghcr.io/endurancetrio/endurancetrio-community`, multi-stage `eclipse-temurin:25-jre-alpine`
- Entrypoint drops privileges via PUID/PGID env vars and applies G1GC JVM tuning via
  `JAVA_XMS`/`JAVA_XMX`, writing GC logs to `logs/gc.log`
- CI: `.github/workflows/publish-image.yml` — triggers on release publish or `workflow_dispatch`;
  on release events it validates `community-vX.Y.Z` on `master`, refuses to overwrite an existing
  image tag, and runs `./mvnw -B verify` before pushing
- Trivy Docker image scanning runs on `community-v*` tags, the weekly schedule
  and `workflow_dispatch` in `.github/workflows/security.yml`
- Deployment Compose assets live under `docker/deployment/`; the published Postgres and application
  ports are loopback-only, intended for local access on the server or SSH tunnel clients

## Planning and backlog (private repo)

The backlog for the whole EnduranceTrio ecosystem lives in GitHub Issues on the private repository
[`endurancetrio/endurancetrio-planning`](https://github.com/endurancetrio/endurancetrio-planning),
organised on the private "EnduranceTrio Planning" Project board:

- **Issue type** (organization-level): Feature, Bug, Improvement, Analysis, Task
- **Effort** (organization-level): High, Medium, Low
- **Status** (board only): Inbox → Backlog → Ready → In Progress → Done
- **Repository label** (planning repository only): exactly one of the labels below

| Label            | Target repository                                                                                             |
|------------------|---------------------------------------------------------------------------------------------------------------|
| `repo:planning`  | [`endurancetrio/endurancetrio-planning`](https://github.com/endurancetrio/endurancetrio-planning)             |
| `repo:tracker`   | [`EnduranceCode/endurancetrio-tracker`](https://github.com/EnduranceCode/endurancetrio-tracker)               |
| `repo:community` | [`EnduranceCode/endurancetrio-community`](https://github.com/EnduranceCode/endurancetrio-community)           |
| `repo:extended`  | [`endurancetrio/endurancetrio-extended`](https://github.com/endurancetrio/endurancetrio-extended)             |
| `repo:workbench` | [`endurancetrio/endurancetrio-data-workbench`](https://github.com/endurancetrio/endurancetrio-data-workbench) |

Every item from **Backlog** onward carries exactly one `repo:*` label, and the first line of its
`## Description` states the same target:
``Target repository: `<owner>/<name>`.``. One item covers one repository; work that spans
repositories is split into linked issues whose `### Dependencies` records the order.

Drafts stay in the running repository's gitignored `tasks/` folder, even when the target is another
repository. The label and target line, not the checkout, say where the work lands.

**Tracker-first shared work.** The tracker is the upstream for the Java, Spring Boot and shared
dependency baseline, and for shared build and deployment work. Upgrade any dependency that also
exists in the tracker `pom.xml`, and make any change to shared `common`/`config` code or to
`apache/` and `docker/` that affects both projects, in the tracker first. Release it as
`tracker-vX.Y.Z` and plan the community side as a second issue that depends on that tag.
Community-only work may be done here directly.

**Tracker domain.** Packages under
`endurancetrio-*/src/{main,test}/java/com/endurancetrio/{app,business,data}/tracker/**`, and Flyway
scripts that target tracker-owned tables, are developed only in the tracker repository and reach
this one through a `tracker-vX.Y.Z` merge. A planning item that changes them is `repo:tracker`, never
a community item.

This repository is public, so unfinished ideas, plans and analyses belong in the planning
repository, never in a commit, an issue or a pull request here. The planning process itself is
documented in the planning repository's README.

Two issue templates live in the planning repository's `.github/ISSUE_TEMPLATE/`: **Quick capture**
and **Backlog item**. The Backlog item body is identical to this repository's
`.github/ISSUE_TEMPLATE/backlog-item.md`; only the template `about` differs, so when one body
changes, change both.

Turning an Inbox issue into a backlog-item draft is done with the `draft-backlog-item` skill
(`.agents/skills/draft-backlog-item/`). It can target any of the five repositories while keeping the
draft in this repository's `tasks/`.

Publishing an approved draft is done with the `publish-backlog-draft` skill
(`.agents/skills/publish-backlog-draft/`). It replaces the issue title and body, replaces any
conflicting `repo:*` label with the draft's label, sets Issue type and Effort when needed, and moves
the issue to **Backlog**.

## Task drafts

`tasks/` is a gitignored staging area for drafts used by the planning skills. Only `tasks/info.md`
is committed.

A draft is never a second copy of an issue:

- A draft exists only until its planning issue exists.
- Once the issue is created or updated, delete the draft. Nothing is archived and no brief is kept.
- The planning issue is the only specification. Change the issue, not a file.

**Handoff convention:** *"Implement planning issue #N"*. The agent reads the issue itself, for
example `gh issue view N -R endurancetrio/endurancetrio-planning --json title,body,labels`.

Nothing else under `tasks/` is part of this workflow.

## Release notes

Published release notes are archived in [`docs/release-notes/`](docs/release-notes) as `vX.Y.Z.md`,
one file per release. Each file is the verbatim body of the GitHub release published from
`endurancetrio/endurancetrio-community`, so a published file is never edited; if the two diverge,
the published body wins.

## Commit messages

Subject: ≤50 chars, capitalized, imperative mood, no period. Body optional (72-char wrap, explains
what/why vs. how). Follows [cbea.ms/git-commit](https://cbea.ms/git-commit/).

Never create commits unless explicitly instructed by the user.
