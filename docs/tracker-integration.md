# Tracker Integration Guide

This document describes how the
[**EnduranceTrio Tracker**](https://github.com/EnduranceCode/endurancetrio-tracker) repository
is integrated into the **EnduranceTrio Community** project. For an overview of the integrations
approach, see the [main README.md](../README.md#integrations).

The Tracker API surface is documented in
[`docs/api-endpoints-tracker.md`](./api-endpoints-tracker.md).

## Table of Contents

1. [Architecture Overview](#architecture-overview)
2. [Integration Workflow](#integration-workflow)
3. [Issue Tracking](#issue-tracking)

## Architecture Overview

The Tracker domain is developed in its own
[`endurancetrio-tracker`](https://github.com/EnduranceCode/endurancetrio-tracker) repository and
incorporated into this project via `git merge`.

Code flows in one direction only:

    Tracker → Community

When merging **EnduranceTrio Tracker** into **EnduranceTrio Community**:

- Upstream code is never modified downstream
- Changes flow only via controlled merges of released versions
- DO NOT automatically bump the Community version
- Version bump depends on the actual impact of the merged code

### Table-Domain Ownership

The Tracker domain is the Java packages under
`endurancetrio-*/src/{main,test}/java/com/endurancetrio/{app,business,data}/tracker/**` in ANY module
(app, business, data), merged from the tracker repository. Database tables are strictly owned by the
domain that created them:

- **Tracker** migrations target only Tracker-domain tables, and may be shipped by the tracker
  upstream as Flyway scripts under `db/migration/{ddl,dml}/{h2,postgres}/` when Tracker entities
  need to be targeted
- **Community** migrations must never create, alter, or reference Tracker-domain tables

This isolation prevents migration interference between the two domains and is enforced
at integration time.

### Dependency and Shared Work Ownership

The tracker is the upstream for the shared build baseline. Java, Spring Boot, Maven plugins and any
dependency that also exists in the tracker `pom.xml` are upgraded in the tracker first and released
as a `tracker-vX.Y.Z` tag; this repository then integrates that release through the merge workflow
below. This keeps the two repositories compatible and avoids divergent dependency versions.

The same tracker-first rule applies to shared work that affects both projects: changes to the shared
`common` and `config` Java packages, and changes to the deployment assets under `apache/` and
`docker/`, are made in the tracker first and released as a `tracker-vX.Y.Z` tag.

Work that exists only in this repository may be changed here.

## Integration Workflow

To incorporate a new Tracker release into Community:

### Step 1 – Add Tracker as a remote

```shell
git remote add tracker git@github.com:EnduranceCode/endurancetrio-tracker.git
```

This only needs to be done once. After that, you can fetch and merge from the `tracker` remote
as needed.

### Step 2 – Create an integration branch

```shell
git checkout master
git pull
git checkout -b integration/tracker-vX.Y.Z
```

### Step 3 – Fetch the Tracker remote and tags

```shell
git fetch tracker --tags
```

### Step 4 – Merge the specific release tag

```shell
git merge tracker-vX.Y.Z --no-commit --no-ff
```

> **Important:** Always merge from a release tag, never from `tracker/master` directly.
> The `--no-commit` and `--no-ff` flags allow you to review the merge before committing,
> which is crucial for resolving conflicts and ensuring the merge is clean.

### Step 5 – Resolve conflicts and implement adaptations

When conflicts arise during a Tracker merge, the Community infrastructure takes precedence.
Follow these rules case-by-case:

| File / Directory                                                                         | Rule                                                                                                                                                                                                                                                                |
|------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `pom.xml`, `endurancetrio-*/pom.xml`                                                     | Shared dependency baseline. Keep the Tracker versions for dependencies present in both POMs and the Community multi-module structure; Community-only dependencies stay here                                                                                         |
| `endurancetrio-app/src/main/resources/application*.yaml`                                 | Tracker may add entries; the Community configuration structure takes precedence                                                                                                                                                                                     |
| `endurancetrio-*/src/main/java/com/endurancetrio/{app,business,data}/{common,config}/**` | Shared infrastructure: annotations, constants, exception handlers, response wrappers, security primitives, filters and app/JPA configuration. Keep the Community structure and Community-only classes; port the Tracker change into the shared classes              |
| `endurancetrio-*/src/test/java/com/endurancetrio/{app,business,data}/common/**`          | Tests follow the code they cover: keep Community-only tests and adapt Tracker changes to the Community structure                                                                                                                                                    |
| `endurancetrio-app/src/test/java/com/endurancetrio/app/config/**`                        | Community tests for the app configuration follow the same rule: keep the Community test and adapt Tracker changes to the Community structure                                                                                                                        |
| `endurancetrio-data/src/main/resources/db/migration/**/*.sql`                            | Tracker migrations only touch Tracker-domain tables; Community migrations never touch them. The application is already configured with `out-of-order: true`, so timestamp-based (`VYYYYMMDDHHMM`) migrations from Tracker are applied safely regardless of ordering |
| `apache/`                                                                                | Shared Apache template. Accept Tracker fixes to headers, proxying and TLS; Community hostnames, domains and paths take precedence                                                                                                                                   |
| `Dockerfile`, `docker/`, `launch-app.sh`                                                 | Shared deployment assets. Keep the Community layout; integrate Tracker runtime/JVM fixes such as `docker/build-assets/entrypoint.sh`                                                                                                                                |
| `.github/workflows/`, `endurancetrio-app/src/test/resources/application-test.yaml`       | Community-owned; use the Community versions                                                                                                                                                                                                                         |
| `.agents/`, `AGENTS.md`, `docs/`, `README.md`                                            | Community-owned shared documentation and agent files. Keep the Community version and re-apply Tracker improvements deliberately, preserving Community planning references                                                                                           |
| `sonar-project.properties`, `set-version.sh`, `mvnw`, `mvnw.cmd`, `.mvn/`                | Shared tooling. Keep the Community versions; integrate Tracker fixes deliberately                                                                                                                                                                                   |
| `.gitignore`                                                                             | Community `.gitignore` covers frontend, IDE, and OS artifacts; use the Community version                                                                                                                                                                            |

Allowed adaptations:

- Glue code and integration adjustments
- Configuration changes specific to the Community context

NOT allowed:

- Rewriting upstream Tracker logic
- Modifying Tracker's package structure

### Step 6 – Validate

```shell
./mvnw clean install
```

This runs the full test suite and ensures the build passes.

### Step 7 – Commit the merge

Add all the changes from the merge, as well as any eventual adaptations, to the staging area:

```shell
git add -A
```

Before committing, review the staged changes to ensure only intended modifications are included:

```shell
git diff --staged
```

After reviewing the staged changes, and if there's no correction to be made, commit with a clear
message referencing the merged Tracker version:

```shell
git commit -m "Merge tracker-vX.Y.Z"
```

### Step 8 – Create a pull request and merge to master

Push the integration branch:

```shell
git push --set-upstream origin integration/tracker-vX.Y.Z
```

Then go to GitHub and create a pull request for review. Once approved, merge it into master with the
following commit message format:

```shell
Integrate Tracker vX.Y.Z
```

### Step 9 – Delete the integration branch

```shell
git branch -d integration/tracker-vX.Y.Z
```

## Issue Tracking

Tracker-domain code is planned and implemented in the
[`endurancetrio-tracker`](https://github.com/EnduranceCode/endurancetrio-tracker) repository;
community-owned code is planned and implemented in this repository.

Both repositories are planned through the EnduranceTrio organisation's internal process. That
process is not public, so this document does not link to it.

The tracker domain is the Java packages under
`endurancetrio-*/src/{main,test}/java/com/endurancetrio/{app,business,data}/tracker/**` in ANY
module (app, business, data), plus any Flyway scripts targeting tracker-domain tables/entities (e.g.
route, telemetry-management). A fix in that code goes to the tracker repository; a fix in
community-owned code, migrations, or staging data is made here.

Work that touches tracker-domain code, or shared build, deployment or Java baseline work that also
exists in the tracker repository, is implemented in the tracker first and then reaches this
repository through a `tracker-vX.Y.Z` merge. This includes shared `common`/`config` code, Java,
Spring Boot and Maven dependency upgrades, and changes under `apache/` and `docker/`. Plan it as two
linked issues: the tracker issue first, and a community issue that depends on the tracker release.
