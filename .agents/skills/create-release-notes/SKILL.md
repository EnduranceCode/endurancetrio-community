---
name: create-release-notes
description: Create release notes for a new EnduranceTrio Tracker release under docs/release-notes, following .github/RELEASE_NOTES_TEMPLATE.md and the established release-note pattern, and validate them. Creating the GitHub release or tag is out of scope.
---

# Create release notes

Use this skill when a new EnduranceTrio Tracker release is being prepared. The output is a
single Markdown file in `docs/release-notes/` whose full contents are copied and pasted,
verbatim, into the GitHub release body on
[`endurancetrio/endurancetrio-tracker`](https://github.com/endurancetrio/endurancetrio-tracker).
The organization repository is the source of truth for published releases and their bodies;
`docs/release-notes/` is the committed archive of those bodies.

The release itself is created manually on the organization repository. **Do not** create the
GitHub release, create or push a tag, or bump the version. Those actions are out of scope.
Commits follow the repository rule in `AGENTS.md`: only create one when explicitly instructed.

`.github/RELEASE_NOTES_TEMPLATE.md` is the single source of truth for the section structure.
Read it every time; never draft from memory. The bundled checker reads the same file, so a
future template edit is picked up automatically.

## Hard rules

- Write the file at `docs/release-notes/vX.Y.Z.md`. The folder is committed, so the file must be
  publishable as-is. A file for an already published release is never edited: the published body
  on the organization repository is the source of truth, so replace the local file with that
  body if the two diverge.
- Release notes cover the changes from the **last published release** on the organization
  repository to the version being released, not merely from the latest tag. A tag can be cut
  without a published release; its changes belong in the next published notes.
- The file is the exact release body: no YAML frontmatter, no wrapping code fence, no
  instructions, no local paths and no HTML comments. Delete every template comment.
- The first line is exactly `# EnduranceTrio Tracker REST API - Release vX.Y.Z` (space, hyphen,
  space, then `v` and the version digits).
- A summary paragraph follows the title, before the first section. Start with
  "This release …", "This patch release …" or, for the first public release, "This is the
  first public release …". Name the headline changes; do not list files.
- Use every top-level section, in this exact order:
  `Breaking Changes`, `Features and Enhancements`, `Bug Fixes`, `Performance & Optimizations`,
  `Refactoring & Technical Debt`, `Documentation`, `Dependency Updates`.
- `### API & User Facing Changes` and `### Core Logic & Business Rules` belong only under
  `Features and Enhancements`. `### Critical & Production Fixes` and `### General Fixes`
  belong only under `Bug Fixes`. Add a subsection only when it has content; never add other
  H3 headings.
- An empty top-level section contains `None.` on its own. The first public release may
  append a short explanation after an em dash (`None — this is the initial release.`). An
  empty subsection is omitted; never write `None.` inside a subsection. Never leave a
  section blank.
- Every entry is a bullet in the form `- **Area** — short description.` (em dash `—`).
  Keep one change per bullet, lead with the affected area, and end the sentence with a period.
  Mention migration versions, event IDs, environment variables and classes in backticks.
- `Breaking Changes` must be actionable: explain the impact and include the exact manual step
  (for example a `psql`/Flyway command) inside a fenced `shell` block indented under the bullet.
- Finish with the fixed deployment footer, preceded by a `---` line:

  ```markdown
  ---

  **Deployment**: the Docker image for this release is published as `ghcr.io/endurancetrio/endurancetrio-tracker:X.Y.Z`. Set `VERSION=X.Y.Z` in the deployment `.env`.
  ```

  An optional `**Acknowledgments**: …` paragraph may follow the deployment footer,
  separated from it by a blank line, but only when the user or release manager explicitly
  asks for it.
- Write in English. Describe shipped, user- or deployment-relevant changes only. Exclude
  `tasks/**`, local AI tooling/agents/skills, task briefs, secrets, and changes that were
  reverted within the same release. Group repeated historical-data work (for example all
  events of a season) instead of listing every row.
- Never invent a change, capability, migration or dependency update. Every entry must be
  supported by the commit/PR range being released.

## Canonical shape

```markdown
# EnduranceTrio Tracker REST API - Release v0.4.3

This release aligns the tracker build baseline with the EnduranceTrio
ecosystem and hardens the deployment runtime.

## Breaking Changes

None.

## Features and Enhancements

### API & User Facing Changes

- **Route management** — route endpoints now expose route metrics and support route updates.

### Core Logic & Business Rules

- **Collation alignment** — PostgreSQL migrations use ICU locale `und` and H2 uses `COLLATION=und` for parity.

## Bug Fixes

### Critical & Production Fixes

None.

### General Fixes

- **Reverse proxy reload** — the vhost template uses `reload` instead of `restart` to avoid unnecessary downtime.

## Performance & Optimizations

- **JVM tuning** — the container entrypoint configures G1GC heap and memory settings for production workloads.

## Refactoring & Technical Debt

- **Build baseline** — upgraded to Java 25, Spring Boot 4.2.0 and Maven 3.10.2 with dependency version properties.

## Documentation

- **Development guide** — `docs/development.md` documents naming conventions, Flyway rules and testing guidance.

## Dependency Updates

- **Spring Boot** — upgraded to 4.2.0.
- **PostgreSQL JDBC** — upgraded to 42.7.15.

---

**Deployment**: the Docker image for this release is published as `ghcr.io/endurancetrio/endurancetrio-tracker:0.4.3`. Set `VERSION=0.4.3` in the deployment `.env`.
```

## Procedure

1. **Determine the version.** Use the version given by the user or task, without its leading
   `v` (for example `0.4.3`). If none was given, read the current project version from the
   Maven POM; only propose that version when it is not already released. If the version is
   ambiguous, stop and ask. Never guess a version.

   ```shell
   ./mvnw -q help:evaluate -Dexpression=project.version -DforceStdout
   ```

2. **Locate the previous published release and verify the new version.** The release-notes
   range starts at the last published release on the organization repository, which is the
   source of truth. Fetch source tags from `origin`, but read the organization repository by
   API/`ls-remote` only — never fetch or pull its objects into this checkout:

   ```shell
   git fetch --tags origin
   gh release list -R endurancetrio/endurancetrio-tracker --limit 50
   git ls-remote --tags "$(git remote get-url organization)" | grep -v '\^{}' | sed 's#.*/##' | sort -V | tail -n 1
   git tag --list 'tracker-v*' --sort=-version:refname | head -1
   printf '%s\n%s\n' "<latest-tag-without-prefix>" "<new-version>" | sort -V | tail -1
   ```

   From the release list, take the entry with the highest version (the list is not guaranteed
   to be version-sorted). Its tag may use the historical `v` prefix or the current `tracker-v`
   prefix. Record its tag as `PREVIOUS_RELEASE_TAG` and its local archive file as
   `docs/release-notes/v<version>.md`. The new version must be greater than the latest
   `tracker-v*` tag. A release that is not greater is a repeat; stop and ask. For the first
   release, use the full history.

3. **Collect everything shipped since that tag.** Inspect commits, merged pull requests and
   the diff:

   ```shell
   git log --oneline --no-merges "${PREVIOUS_RELEASE_TAG}..HEAD"
   git log --oneline --merges "${PREVIOUS_RELEASE_TAG}..HEAD"
   git diff --stat "${PREVIOUS_RELEASE_TAG}..HEAD"
   git log -1 --format=%cI "${PREVIOUS_RELEASE_TAG}"
   gh pr list --repo EnduranceCode/endurancetrio-tracker \
     --state merged --limit 100 --json number,title,mergedAt
   ```

   Only include pull requests merged after the previous published release tag. Read the
   relevant pull request bodies when a commit message is not enough. Skip anything outside the
   release range. This range may span several `tracker-v*` tags if some were cut but never
   published; all shipped changes belong in the one notes file for the new release.

4. **Classify each change.** Put it in the single best section:

   | Section | Use it for |
   | --- | --- |
   | `Breaking Changes` | Removed/renamed schema or API contracts, required extensions or manual migrations, removed configuration, incompatible behaviour |
   | `Features and Enhancements / API & User Facing Changes` | Endpoints, authentication, Swagger/OpenAPI, user-visible API behaviour |
   | `Features and Enhancements / Core Logic & Business Rules` | Domain model, migrations, validation, business rules |
   | `Bug Fixes / Critical & Production Fixes` | Data corruption, security, production outages, deployment blockers |
   | `Bug Fixes / General Fixes` | Minor UI and behaviour corrections |
   | `Performance & Optimizations` | Caching, indexes, query tuning, bundle size, JVM tuning |
   | `Refactoring & Technical Debt` | Internal restructuring, tooling/CI/build changes without user-visible behaviour |
   | `Documentation` | `docs/`, `DATABASE.md`, `AGENTS.md`, Javadoc and guides |
   | `Dependency Updates` | Java, Spring Boot, PostgreSQL, Maven plugins, Docker base image updates |

   If a change could fit two sections, choose the one a release reader cares about most and
   do not duplicate it.

5. **Write the file.** Create `docs/release-notes/vX.Y.Z.md` using the
   canonical shape. Keep it complete enough to understand the release, without turning into a
   changelog of every commit.

6. **Validate before reporting.** Run the checker with the exact version:

   ```shell
   python3 .agents/skills/create-release-notes/scripts/check-release-notes.py \
     --version 0.4.3 \
     --file docs/release-notes/v0.4.3.md
   ```

   Every `ERROR` must be fixed. Review every `WARNING`, especially bullets that do not follow
   `- **Area** — description`; fix them unless there is a reason to keep the wording.

## Deliverables

Report the file path, the release version, the previous published release (tag and version)
used as the range start, the sections that received content, and the checker result. Also state
that the release body is published on `endurancetrio/endurancetrio-tracker` with title `vX.Y.Z`
and tag `tracker-vX.Y.Z`. Do not create the release or tag.
