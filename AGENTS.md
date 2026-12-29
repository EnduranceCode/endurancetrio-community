# EnduranceTrio Tracker — Agent Guide

## Quick start

```shell
cp endurancetrio-app/src/main/resources/template-secrets.yaml \
   endurancetrio-app/src/main/resources/application-secrets.yaml
./launch-app.sh   # compiles and runs with the local profile on port 8081
```

PostgreSQL must be running with schema `endurancetrio_tracker` and the credentials filled in
`application-secrets.yaml`. Activate the initial account on first start via `FIRST_OWNER` +
`FIRST_HASH` env vars.

IntelliJ: `.run/TrackerApplication.run.xml` (Temurin 25, local profile).

## Build & test

- `./mvnw clean install` — full build (all 3 modules)
- `./mvnw verify` — builds, runs all tests and enforces the JaCoCo coverage check;
  `./mvnw verify javadoc:aggregate` also validates Javadoc
- `./mvnw test` — all tests; `./mvnw test -pl endurancetrio-business` — single module;
  `./mvnw -pl endurancetrio-business test -Dtest=RouteServiceMainTest` — single test class
- Tests use H2 in PostgreSQL-compatibility mode (H2-specific Flyway migrations). No external DB.
- `./mvnw verify org.sonarsource.scanner.maven:sonar-maven-plugin:sonar
  -Dsonar.projectKey=endurancecode_endurancetrio-tracker` — manual SonarQube Cloud analysis
- `./set-version.sh X.Y.Z` — update all module versions (`--commit --tag --push` optional); manual
  fallback `./mvnw versions:set -DnewVersion=X.Y.Z`, then `versions:commit` or `versions:revert`
- CI: `.github/workflows/verify.yml` runs `./mvnw -B verify javadoc:aggregate` plus the PostgreSQL
  `migrations` job on PRs gated by `PR_VERIFY`, on `tracker-v*` tags and `workflow_dispatch`; the
  SonarQube Cloud step additionally requires `SONAR_ENABLED == 'true'`
- `.github/workflows/dependency-submission.yml` submits the resolved Maven dependency graph for
  same-repository PR heads (gated by `PR_VERIFY`) and every `master` push so `dependency-review` in
  `.github/workflows/security.yml` compares resolved snapshots; `dependency-review` retries on
  snapshot warnings because submission and review are separate workflows

## Architecture

Spring Boot 4 / Java 25 multi-module Maven project: REST API for IoT device telemetry tracking with
API key auth.

Three Maven modules in dependency order `endurancetrio-data` (JPA entities, repositories, Flyway
migrations) → `endurancetrio-business` (services, DTOs, mappers, validators) → `endurancetrio-app`
(Spring Boot, REST controllers, security, config). Only `endurancetrio-app` produces an executable
JAR.

Entrypoint: `com.endurancetrio.app.TrackerApplication` (port 8081; scans `com.endurancetrio`,
`@EntityScan` + `@EnableJpaRepositories` on `com.endurancetrio.data`).

## Key conventions

- Controller pattern: `DomainAPI` interface (OpenAPI annotations) → `DomainRestController` impl
  (with `@EnduranceTrioRestController`)
- API controllers use `@EnduranceTrioRestController` for REST endpoints
- Exception handlers: `EnduranceTrioExceptionHandlerAuth` handles authentication/authorization
  failures globally; `EnduranceTrioExceptionHandlerAPI` handles `@EnduranceTrioRestController`
  exceptions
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
  `endurancetrio_tracker`, baseline version `0`; DDL and DML scripts are duplicated per database,
  and every new migration must be added to both `h2` and `postgres` directories
- DB naming: snake_case, plural table names, constraint prefixes (`pk_`, `fk_`, `uk_`, `chk_`,
  `idx_`, `seq_`)
- Config files (`*.yaml`, `*.properties`): keys ordered alphabetically (root-level and nested).
  See [`docs/development.md`](docs/development.md#configuration-file-key-ordering)
- Javadoc HTML: must use valid HTML — no self-closing tags (e.g., `<a href="..." />`), no stray
  closing tags. Verify with `mvn javadoc:aggregate`

## Testing

- Tests use H2 in PostgreSQL compatibility mode
  (`jdbc:h2:mem:endurancetrio_tracker;MODE=PostgreSQL;DATABASE_TO_LOWER=TRUE;COLLATION=und`)
- Test config: `endurancetrio-app/src/test/resources/application-test.yaml`
- All tests are pure unit tests (no Spring context); business tests use
  `@ExtendWith(MockitoExtension.class)` (pure Mockito)
- Flyway migrations for H2 are in `db/migration/ddl/h2` and `db/migration/dml/h2`
- Tests do NOT require PostgreSQL — H2 is fully self-contained. `PostgresMigrationTest` runs only
  when the `ET_POSTGRES_TEST_*` environment variables are set (the CI `migrations` job); otherwise
  it is skipped
- Full testing conventions documented in [`docs/development.md#testing`](docs/development.md#testing)

## Tracker integration (dual-repo)

The tracker domain is the Java packages under
`endurancetrio-*/src/{main,test}/java/com/endurancetrio/{app,business,data}/tracker/**` in ANY
module (app, business, data), plus the Flyway scripts under
`db/migration/{ddl,dml}/{h2,postgres}/` that target tracker-domain tables/entities (e.g. route,
telemetry-management). It is developed in this repository and incorporated into
[`EnduranceCode/endurancetrio-community`](https://github.com/EnduranceCode/endurancetrio-community)
via a `tracker-vX.Y.Z` tag `git merge`; see the community
[`docs/tracker-integration.md`](https://github.com/EnduranceCode/endurancetrio-community/blob/master/docs/tracker-integration.md).
Code flows one way: Tracker → Community; never pull, fetch or merge code from the community
repository. There is no per-repository `issues/` staging folder.

Issues found in tracker-domain code or migrations are planned as `repo:tracker` items in the
planning repository and fixed in this repository. Issues in community-owned code, migrations or
historical data are planned as `repo:community` items and fixed in the community repository.

Shared dependency upgrades — Java, Spring Boot, Maven plugins and any dependency that also exists in
the community `pom.xml` — are made in this repository first, released as a `tracker-vX.Y.Z` tag,
and then merged into community. The same applies to shared work that affects both projects:
changes to the shared `common` and `config` Java packages and their tests, and changes to the
deployment assets under `apache/` and `docker/`. Tracker-only work may stay tracker-only; work that
exists only in the community repository is done there.

## Tracker release topology (dual-repo)

- Source development repository: [`EnduranceCode/endurancetrio-tracker`](https://github.com/EnduranceCode/endurancetrio-tracker)
- Release and image publishing repository: [`endurancetrio/endurancetrio-tracker`](https://github.com/endurancetrio/endurancetrio-tracker)
- Deployment image: `ghcr.io/endurancetrio/endurancetrio-tracker`
- GHCR credentials: `GHCR_USERNAME` and `GHCR_SECRET` are repository secrets on the organization
  repository (see `.github/workflows/publish-image.yml`)
- Code flows one way: `origin` → `organization`. Never pull, fetch or merge code from
  `organization`; plain `git pull` targets `origin/master`. The organization remote exists only to
  publish releases and images.
- Tags follow `tracker-vX.Y.Z` (X major, Y minor, Z patch) and must be **annotated**
  (`git tag -a tracker-vX.Y.Z -m "vX.Y.Z"`), then pushed with `git push origin tracker-vX.Y.Z`;
  example `tracker-v1.0.0`. Tags are immutable, represent released state only and are the only safe
  merge anchors for community integration.

## Frontend

None — this repository is a REST API only and has no frontend.

## Authentication (API)

Dual-header scheme on `/api/**`:
- `ET-Owner: <account-name>`
- `Authorization: Bearer <api-key>`

API keys are bcrypt hashes (cost 12). First account via `FIRST_OWNER` + `FIRST_HASH` env vars.
Generate a key with `openssl rand -base64 32` and its hash with
`python3 -c "import bcrypt; print(bcrypt.hashpw('KEY'.encode('utf-8'), bcrypt.gensalt(rounds=12)).decode('utf-8'))"`.

All internal endpoints are under `/api/tracker/v1/`; the proxy strips the `/api` prefix for
external access. Swagger UI is at `/swagger-ui/index.html` (port 8081), with two groups:
`Tracker Domain (LOCAL)` and `Tracker Domain (PROD)`. Actuator endpoints exist at port 8081 but are
not public: `/actuator/**` is denied by the security chain (403). The container healthcheck probes
the public `/v3/api-docs` instead.

## Configuration

| File                                | Purpose                                                                                    |
|-------------------------------------|--------------------------------------------------------------------------------------------|
| `application.yaml`                  | defaults (datasource, JPA, Flyway, port 8081)                                              |
| `application-{local,dev,prod}.yaml` | profile-specific overrides                                                                 |
| `application-secrets.yaml`          | credentials (gitignored, from `template-secrets.yaml`)                                     |
| `application-test.yaml`             | H2 in-memory DB for tests                                                                  |
| `pom.xml`                           | SonarQube Cloud organization, project key, host, exclusions and shared dependency versions |

Profiles: `local` (localhost PG, schema `endurancetrio_tracker`), `dev`/`prod` (env-var PG via
`DB_URL`, `DB_USERNAME`, `DB_SECRET`), `test` (H2). Activate via
`-Dspring.profiles.active=local` or `-Dspring-boot.run.profiles=local`.

## Docker

- Image: `ghcr.io/endurancetrio/endurancetrio-tracker`, multi-stage `eclipse-temurin:25-jre-alpine`
- Entrypoint drops privileges via PUID/PGID env vars and applies G1GC JVM tuning via
  `JAVA_XMS`/`JAVA_XMX`, writing GC logs to `logs/gc.log`
- CI: `.github/workflows/publish-image.yml` — triggers on release publish or `workflow_dispatch`;
  on release events it validates `tracker-vX.Y.Z` on `master`, refuses to overwrite an existing
  image tag, and runs `./mvnw -B verify` before pushing
- Trivy Docker image scanning runs on `tracker-v*` tags, the weekly schedule and `workflow_dispatch`
  in `.github/workflows/security.yml`
- Deployment Compose assets live under `docker/deployment/`; the published tracker port mapping is
  loopback-only (`127.0.0.1:${TRACKER_EXT_PORT}:${TRACKER_INT_PORT}`), intended for local access on
  the server or SSH tunnel clients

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
exists in the community `pom.xml`, and make any change to shared `common`/`config` code or to
`apache/` and `docker/` that affects both projects, in the tracker first. Release it as
`tracker-vX.Y.Z` and plan the community side as a second issue that depends on that tag.
Tracker-only work may be done here directly.

**Tracker domain.** Packages under
`endurancetrio-*/src/{main,test}/java/com/endurancetrio/{app,business,data}/tracker/**`, and Flyway
scripts that target tracker-owned tables, are developed only in the tracker repository and reach
the community repository through a `tracker-vX.Y.Z` merge. A planning item that changes them is
`repo:tracker`, never a community item.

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
`endurancetrio/endurancetrio-tracker`, so a published file is never edited; if the two diverge,
the published body wins.

## Commit messages

Subject: use a `[TRACKER]` prefix, ≤50 chars, capitalized, imperative mood, no period. Body optional
(72-char wrap, explains what/why vs. how). Follows
[cbea.ms/git-commit](https://cbea.ms/git-commit/).

Never create commits unless explicitly instructed by the user.
