# AGENTS.md

## Project

Spring Boot 4 / Java 25 multi-module Maven project. REST API for IoT device telemetry tracking with
API key auth.

## Modules (dependency order: data -> business -> app)

| Module                   | Role                                                |
|--------------------------|-----------------------------------------------------|
| `endurancetrio-data`     | JPA entities, repositories, Flyway migrations       |
| `endurancetrio-business` | Services, DTOs, mappers, validators                 |
| `endurancetrio-app`      | Spring Boot app, REST controllers, security, config |

Entrypoint: `com.endurancetrio.app.TrackerApplication` (scans `com.endurancetrio`, `@EntityScan` +
`@EnableJpaRepositories` on `com.endurancetrio.data`).

## Commands

| Action                 | Command                                                                                                                                                                                                                            |
|------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Build all              | `./mvnw clean install`                                                                                                                                                                                                             |
| Build skip tests       | `./mvnw clean package -DskipTests`                                                                                                                                                                                                 |
| Run (local)            | `./launch-app.sh` (compiles + runs with `local` profile, port 8081)                                                                                                                                                                |
| Run single module      | `./mvnw -pl endurancetrio-app -am spring-boot:run -Dspring-boot.run.profiles=local`                                                                                                                                                |
| Run all tests          | `./mvnw verify`                                                                                                                                                                                                                    |
| Run single test class  | `./mvnw -pl endurancetrio-business test -Dtest=RouteServiceMainTest`                                                                                                                                                               |
| Version bump           | `mvn versions:set -DnewVersion=X.Y.Z` (then `versions:commit` or `versions:revert`)                                                                                                                                                |
| Generate API key       | `openssl rand -base64 32`                                                                                                                                                                                                          |
| API key bcrypt hash    | `python3 -c "import bcrypt; print(bcrypt.hashpw('KEY'.encode('utf-8'), bcrypt.gensalt(rounds=12)).decode('utf-8'))"`                                                                                                               |
| Docker build & push CI | Triggered by GitHub release or `workflow_dispatch` — see `.github/workflows/publish-image.yml`                                                                                                                                     |
| Security scanning CI   | Triggered by PR (gated by `PR_VERIFY`), `tracker-v*` tag, weekly schedule and `workflow_dispatch` — see `.github/workflows/security.yml`                                                                                           |
| SonarQube Cloud CI     | Runs in the `verify` job of `.github/workflows/verify.yml` (PR gated by `PR_VERIFY`, `tracker-v*` tag and `workflow_dispatch`); the `Analyze with SonarQube Cloud` step requires the repository variable `SONAR_ENABLED == 'true'` |

## Local setup

1. `cp endurancetrio-app/src/main/resources/template-secrets.yaml endurancetrio-app/src/main/resources/application-secrets.yaml` and fill DB credentials
2. PostgreSQL must be running with schema `endurancetrio_tracker`
3. Activate initial account via `FIRST_OWNER` + `FIRST_HASH` env vars on first start

## Testing

- Tests use H2 in PostgreSQL compatibility mode (`jdbc:h2:mem:endurancetrio_tracker;MODE=PostgreSQL;DATABASE_TO_LOWER=TRUE;COLLATION=und`)
- Test config: `endurancetrio-app/src/test/resources/application-test.yaml`
- Business tests use `@ExtendWith(MockitoExtension.class)` (pure Mockito, no Spring context)
- Flyway migrations for H2 are in `db/migration/ddl/h2` and `db/migration/dml/h2`
- Tests do NOT require PostgreSQL — H2 is fully self-contained
- Full testing conventions documented in [docs/development.md#testing](docs/development.md#testing)

## API

- All internal endpoints under `/api/tracker/v1/`; proxy strips `/api` prefix for external access
- Dual-header auth: `Authorization: Bearer <key>` + `ET-Owner: <owner>`
- Swagger UI at `/swagger-ui/index.html` (port 8081). Two groups: `Tracker Domain (LOCAL)` vs `Tracker Domain (PROD)`
- Actuator endpoints exist at port 8081 but are not public: `/actuator/**` is denied by the security chain (403). The container healthcheck probes the public `/v3/api-docs` instead

## Flyway

- Version format: `Vyyyymmdd.nnn__description.sql`
- DDL and DML scripts are duplicated per database (`h2/` vs `postgres/`)
- Schema: `endurancetrio_tracker`
- Baseline version: `0`
- New migrations must be added to both `h2` and `postgres` directories

## Tag naming

- Tags follow the pattern `tracker-vX.Y.Z` where X is major, Y is minor, Z is patch
- Tags must be **annotated** (use `git tag -a`)
- Push with `git push origin tracker-vX.Y.Z`
- Example: `tracker-v1.0.0`

## Tracker release topology (dual-repo)

- Source development repository: [`EnduranceCode/endurancetrio-tracker`](https://github.com/EnduranceCode/endurancetrio-tracker)
- Release and image publishing repository: [`endurancetrio/endurancetrio-tracker`](https://github.com/endurancetrio/endurancetrio-tracker)
- Deployment image: `ghcr.io/endurancetrio/endurancetrio-tracker`
- GHCR credentials: `GHCR_USERNAME` and `GHCR_SECRET` are repository secrets on the organization repository (see `.github/workflows/publish-image.yml`)
- Code flows one way: `origin` → `organization`. Never pull, fetch or merge code from `organization`; plain `git pull` targets `origin/master`. The organization remote exists only to publish releases and images.

## Planning and backlog (private repo)

The backlog for the whole EnduranceTrio ecosystem lives in GitHub Issues on the private repository
[`endurancetrio/endurancetrio-planning`](https://github.com/endurancetrio/endurancetrio-planning),
organised on the private "EnduranceTrio Planning" Project board:

- **Issue type** (organization-level): Feature, Bug, Improvement, Analysis, Task
- **Effort** (organization-level): High, Medium, Low
- **Status** (board only): Inbox → Backlog → Ready → In Progress → Done
- **Repository label** (planning repository only): exactly one of the labels below

| Label | Target repository |
|---|---|
| `repo:community` | [`EnduranceCode/endurancetrio-community`](https://github.com/EnduranceCode/endurancetrio-community) |
| `repo:tracker` | [`EnduranceCode/endurancetrio-tracker`](https://github.com/EnduranceCode/endurancetrio-tracker) |
| `repo:workbench` | [`endurancetrio/endurancetrio-data-workbench`](https://github.com/endurancetrio/endurancetrio-data-workbench) |
| `repo:planning` | [`endurancetrio/endurancetrio-planning`](https://github.com/endurancetrio/endurancetrio-planning) |

- **One item = one repository.** The `repo:*` label and the `Target repository:` line in the issue
  body identify where the work lands. Cross-repo work is split into one issue per repository and
  ordered through `### Dependencies`.
- **Tracker is upstream for the shared build baseline.** Java, Spring Boot, Maven plugins and any
  dependency that also exists in the community `pom.xml` are upgraded and released in the tracker
  first, then integrated in community through a `tracker-vX.Y.Z` merge. A planning item that
  changes them is `repo:tracker`, with a dependent `repo:community` integration issue.
- **Tracker-domain code stays in tracker.** Packages under
  `endurancetrio-*/src/{main,test}/java/com/endurancetrio/{app,business,data}/tracker/**` and
  tracker-owned Flyway migrations are changed in this repository.
- **Public repository rule.** This repository is public, so unfinished ideas, plans and analyses
  belong in the planning repository, never in a commit, issue or pull request here.
- **Handoff.** When the user asks to implement a planning issue, read it with
  `gh issue view <number> -R endurancetrio/endurancetrio-planning` and treat the issue as the
  specification.

Use `.agents/skills/draft-backlog-item/SKILL.md` to draft backlog items and
`.agents/skills/publish-backlog-draft/SKILL.md` to publish an approved draft.

## Task drafts

`tasks/` is a gitignored staging area for planning drafts. Only `tasks/info.md` is committed.
Drafts are temporary: once their content is moved into the planning issue, delete the draft. The
planning issue is the only specification.

## Code conventions

- **No `Impl` suffix** — service implementations use `Main` (e.g., `RouteServiceMain`). Descriptive suffixes preferred.
- **Controller pattern**: `DomainAPI` interface (OpenAPI annotations) + `DomainRestController` impl (with `@EnduranceTrioRestController`)
- **Method ordering**: Controllers follow Swagger display order. Services grouped by entity then CRUD (CREATE, READ, UPDATE, DELETE, UTILITY). Private methods after all public, alphabetically.
- **Flyway naming**: `V<yyyymmdd>.<seq>__description.sql`
- **DB naming**: snake_case, plural table names, constraints prefixed: `pk_`, `fk_`, `uk_`, `chk_`, `idx_`
- **Javadoc HTML**: must use valid HTML — no self-closing tags (e.g., `<a href="..." />`), no stray closing tags. Verify with `mvn javadoc:aggregate`

## Profiles

| Profile | Config file              | DB                                                         |
|---------|--------------------------|------------------------------------------------------------|
| `local` | `application-local.yaml` | PostgreSQL (localhost:5432)                                |
| `dev`   | `application-dev.yaml`   | PostgreSQL (env vars `DB_URL`, `DB_USERNAME`, `DB_SECRET`) |
| `prod`  | `application-prod.yaml`  | PostgreSQL (env vars)                                      |

## Docker

- Multi-stage build (`eclipse-temurin:25-jre-alpine`)
- Runs as non-root user `endurancetrio` with PUID/PGID host mapping via entrypoint
- Image published to `ghcr.io/endurancetrio/endurancetrio-tracker`
- Trivy Docker image scanning runs on `tracker-v*` tags, the weekly schedule and `workflow_dispatch`
  in `.github/workflows/security.yml`

## Release notes

Published release notes are archived in [`docs/release-notes/`](docs/release-notes) as `vX.Y.Z.md`,
one file per release. Each file is the verbatim body of the GitHub release published from
`endurancetrio/endurancetrio-tracker`, so a published file is never edited; if the two diverge,
the published body wins.

## Commit messages

Subject: Use a "[TRACKER]" prefix, ≤50 chars, capitalized, imperative mood, no period. Body
optional (72-char wrap, explains what/why vs. how).
Follows [cbea.ms/git-commit](https://cbea.ms/git-commit/).
