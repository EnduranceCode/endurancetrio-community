---
name: draft-backlog-item
description: Draft a backlog-item planning issue into tasks/ from an Inbox issue on the endurancetrio/endurancetrio-planning project board (https://github.com/orgs/endurancetrio/projects/1), for any repository in the EnduranceTrio ecosystem, using a senior-developer refinement interview. Never invents detail and never writes to GitHub. Validates the draft, its repository label and its target-repository line with the bundled checker.
---

# Draft a backlog item

Use this skill when the user gives an issue from
[`endurancetrio/endurancetrio-planning`](https://github.com/endurancetrio/endurancetrio-planning)
that is in the **Inbox** column of the
[EnduranceTrio Planning board](https://github.com/orgs/endurancetrio/projects/1), and asks for a
draft in `tasks/` following the planning repository backlog template (`.github/ISSUE_TEMPLATE/backlog-item.md` in `endurancetrio/endurancetrio-planning`).

The issue may be a **Quick capture** (`capture.md`) with only a one- or two-line `## Idea`, or a
partly triaged item. Either way the goal is a draft that can be handed to a junior developer or
another agent **with no further input**.

Planning is ecosystem-wide. The draft targets exactly one repository, recorded by its `repo:*`
label and by the first line of `## Description`:

| Label            | Target repository                            |
|------------------|----------------------------------------------|
| `repo:planning`  | `endurancetrio/endurancetrio-planning`       |
| `repo:tracker`   | `EnduranceCode/endurancetrio-tracker`        |
| `repo:community` | `EnduranceCode/endurancetrio-community`      |
| `repo:extended`  | `endurancetrio/endurancetrio-extended`       |
| `repo:workbench` | `endurancetrio/endurancetrio-data-workbench` |

The draft is always written under this repository's `tasks/`, even when the target is another
repository. The label and target line state where the work lands.

## Hard rules

- **Validate the input and verify Inbox before drafting.** Fetch the issue by the provided number
  first. Then confirm it is open and on the board with Status **Inbox**. Nothing is interviewed or
  drafted until both checks pass.
- **Settle the target repository before the interview.** Exactly one of the five `repo:*` labels
  applies. If the capture does not make it obvious, ask before asking anything else. Cross-repo work
  is never squeezed into one issue: split it into one issue per repository, make the community issue
  depend on the tracker issue and its `tracker-vX.Y.Z` release, and record that ordering in
  `### Dependencies`.
- **Plan tracker work from here when it is tracker work.** It is legitimate for this skill, running
  in the community repository, to draft a `repo:community`, `repo:extended`, `repo:workbench` or
  `repo:planning` item. The draft still lives in this repository's `tasks/`; only the label and
  target line point elsewhere. Both sides of a split live on the private planning repository,
  `endurancetrio/endurancetrio-planning`.
- **Tracker-first applies to shared work, not only shared dependencies.** Java, Spring Boot, Maven
  plugins and any dependency that also exists in the tracker `pom.xml` are upgraded in the tracker
  first. The same applies to shared build and deployment work that affects both projects: the
  `common` and `config` Java packages and their tests, `apache/`, and `docker/`. Implement the
  change in the tracker, release it as `tracker-vX.Y.Z`, and plan the community side as a second
  issue whose `### Dependencies` names the tracker issue and tag. The community issue is blocked
  until that release is merged. Community-only work, including a community-only change inside a
  shared file, stays a single community issue.
- **Tracker-domain code is tracker work.** Packages under
  `endurancetrio-*/src/{main,test}/java/com/endurancetrio/{app,business,data}/tracker/**`, and
  Flyway scripts that target tracker-owned tables, are changed only in `endurancetrio-tracker` and
  reach the community repository through a `tracker-vX.Y.Z` merge. A draft that changes them carries
  `repo:tracker`; it may cite community paths in `### Context` only to explain the integration.
- **Verify facts in the target repository.** A path, class or endpoint must exist in the repository
  named by the label, not in whichever repository the session happens to have open. Community paths
  are checked locally; tracker and workbench paths with
  `gh api repos/<owner>/<name>/contents/<path>?ref=<branch>` or a temporary worktree under
  `/tmp/opencode/`. The tracker's default branch is `master`; the workbench's is `master`.
- **Never invent detail.** Every statement in the draft must come from one of three sources:
    1. the provided issue (title, body, labels or other explicit content);
    2. the codebase, verified by search (paths, classes, methods, existing behaviour);
    3. an explicit answer from the product owner (PO) during the refinement interview.
       Anything else is an open question.
- **When in doubt, ask.** An assumption guessed into a draft becomes a bug in the implementation.
  A question is cheaper than a wrong specification.
- **Act as a senior developer in a refinement meeting.** Interview first; do not silently turn a
  vague capture into a polished specification.
- **Local output only.** Write exactly one file under `tasks/`. Scratch files (the refinement log)
  go only under `/tmp/opencode/`. Never run `gh issue edit`, never change a project field, never
  move the issue out of Inbox, never create a commit, never edit any other file.
- **A deferred or unanswered point is an open question, not a default.** If the PO answers "I don't
  know", defers, or stops answering, record it as an open question. Do not write the draft while
  any question is open; report the blockers instead.
- **Never assume an empty section means "not applicable".** Delete `### Out of scope` or
  `### Dependencies` only after the PO confirms there is genuinely nothing to put in them.
- **The draft is temporary.** Once its content is moved into the issue body, delete the draft (see
  `tasks/info.md`). State this in the final report.

## Input

The skill accepts exactly these two forms:

- `#N`: the issue number `N` in `endurancetrio/endurancetrio-planning`.
- `https://github.com/endurancetrio/endurancetrio-planning/issues/N`: extract `N` from the URL.

Any other form (another repository, a pull request, a bare number without `#`, a project URL) is
rejected: ask the user to restate the reference. The source repository and board are fixed:
issue repository `endurancetrio/endurancetrio-planning`, organisation `endurancetrio`, project #1.

## Procedure

### 1. Validate the input and fetch the issue

```shell
gh issue view N -R endurancetrio/endurancetrio-planning \
  --json number,title,body,labels,state,url
```

Stop and ask if the issue is not `OPEN`.

### 2. Verify the issue is in Inbox

The Projects v2 `items` connection has no filter argument, so page through the board and match the
issue number. The query is shipped in `scripts/project-items.graphql`. Run the first page with:

```shell
jq -n --argjson after null --rawfile q .agents/skills/draft-backlog-item/scripts/project-items.graphql \
  '{query:$q, variables:{after:$after}}' | gh api graphql --input -
```

For each following page, pass the previous `endCursor` as `AFTER` and use:

```shell
jq -n --arg after "$AFTER" --rawfile q .agents/skills/draft-backlog-item/scripts/project-items.graphql \
  '{query:$q, variables:{after:(if $after == "" then null else $after end)}}' | gh api graphql --input -
```

Continue until `hasNextPage` is false. For each node, read the value whose `field.name` is `Status`.
The issue must appear once, with `content.number` equal to `N` and Status `Inbox`. Otherwise stop
and
ask how to proceed.

### 3. Read the source material

- `.github/ISSUE_TEMPLATE/backlog-item.md`: the single source of truth for the draft's structure.
  The planning repository copy differs only in the frontmatter `about` line.
- `tasks/info.md`: the task-draft rules and the handoff convention.
- `AGENTS.md`: the planning and backlog conventions.
- The target repository's conventions. For `repo:community`, this repository's `AGENTS.md` and
  `docs/`. For another target, read its `AGENTS.md` with
  `gh api repos/<owner>/<name>/contents/AGENTS.md?ref=<branch>` when the repository is not checked
  out locally.
- When the issue reads like a Quick capture, the planning repository's `capture.md`:
  `gh api repos/endurancetrio/endurancetrio-planning/contents/.github/ISSUE_TEMPLATE/capture.md`.

### 4. Open the refinement log

Create `/tmp/opencode/refine-N.md`, or resume it if it exists. Record there:

- the **confirmed facts**: everything the issue states, listed back to the PO;
- every **answer** received, with the question it answers;
- every **open question** and every **blocker**.

The log is what lets an interrupted refinement resume without asking again. Delete it after the
draft has been validated.

### 5. Run the refinement interview

Ask the PO, in batches of at most five questions. Each question states the options, and where there
are alternatives, a recommendation. Use the `question` tool for decisions.

Interview checklist (ask only what the issue and the codebase do not already answer):

- **Target repository**: which of the four labels applies. Confirm the target even when the capture
  suggests it; a wrong target invalidates every later answer. For cross-repo work, settle the split
  and the blocking order of the linked issues.
- **Release or integration step**: whether the item ends with a tracker release (`tracker-vX.Y.Z`), a
  merge into the community repository, or neither. If it touches shared build, deployment or Java
  baseline files, the tracker release comes first and the community issue depends on it.
- **Tracker-first applicability**: whether the item upgrades Java, Spring Boot, a Maven plugin or any
  dependency that also exists in the tracker `pom.xml`, or changes shared `common`/`config` code,
  `apache/` or `docker/`. If it does, the draft is the tracker issue and a second community
  integration issue is planned, blocked by the tracker release.
- **Problem and goal**: what must be built or fixed, why, and what outcome defines success.
- **Users and impact**: who is affected and which pages, endpoints or flows change.
- **Scope**: exactly what is in, and which files, classes, endpoints or tables may change.
- **Out of scope**: what must not change or is deferred. Confirm explicitly if nothing is excluded.
- **Approach**: the chosen design. Present alternatives with a recommendation; record the rejected
  alternatives and why.
- **Functional rules**: defaults, mandatory versus optional parameters, validation, normalisation,
  ordering, empty and no-match states, error handling, edge cases, backwards compatibility.
- **UI and accessibility**: controls, labels, responsive behaviour, metadata and SEO, and both
  locales (`messages.properties` and `messages_pt.properties`).
- **Data**: whether a migration is needed, existing columns and constraints, the data source of each
  dropdown or filter, and the cost of querying it.
- **Non-functional concerns**: performance, caching, security, analytics, observability.
- **Testing**: unit, Mockito, Spring slice or integration; which classes and scenarios.
- **Dependencies**: other issues, pull requests, migrations, prerequisites. Confirm explicitly if
  there are none.
- **Acceptance criteria**: one testable statement per bullet. The PO confirms or amends the list.

### 6. Confirm the complete scope

Before writing, read the whole intended scope back to the PO in one message: in scope, out of scope,
rules, approach and acceptance criteria. Write the draft only after an explicit approval. Any change
the PO asks for restarts this step.

### 7. Verify codebase facts

Every path, class, method, endpoint, template, message key and migration version in the draft must
be found in the **target repository** before it is written. For `repo:community`, use `glob` for file
names, `grep` for symbols and keys, and `read` to confirm the content. For another target, query it at
the label's default branch with `gh api repos/<owner>/<name>/contents/<path>?ref=<branch>`, or check
the repository out under `/tmp/opencode/` and search that. A community path may never be presented as
a tracker or workbench fact.

Record only what exists. A code fact never becomes a product decision: if the issue is silent on the
desired behaviour, ask the PO rather than copying the current behaviour.

### 8. Write the draft

Create exactly one file, `tasks/draft-<N>-<slug>.md`, where `<N>` is the issue number and `<slug>`
is a
short kebab-case summary of the issue title, for example
`tasks/draft-11-events-directory-search.md`. If the file already exists, ask before overwriting it.

Copy the frontmatter from `.github/ISSUE_TEMPLATE/backlog-item.md`, set `title` to the issue title
or to a PO-approved refined title, and set `labels` to exactly one repository label, for example
`labels: 'repo:tracker'`. Keep the H2 and H3 structure and order from the template:

`## Description` with `### Context`, `### Scope`, `### Out of scope`, `### Approach`,
`### Implementation notes`, `### Testing`, `### Dependencies`, then `## Acceptance Criteria`.

Rules while writing:

- The **first non-empty line of `## Description`** is the target line, matching the label exactly:
  ``Target repository: `<owner>/<name>`.``. The summary follows after a blank line.
- Replace every template comment and placeholder with real content. Remove the comments entirely.
- No `TODO`, `TBD`, `TBA`, `FIXME`, `???`, "to be decided" or template prompt text may remain.
- `### Context` lists verified paths in backticks, one per bullet, with what each one does today.
  Only paths that exist in the target repository belong here.
- `### Dependencies` names the prerequisite issue numbers and any `tracker-vX.Y.Z` tag, in the order
  the work must happen. When the item is split across repositories, state that the community issue is
  blocked by the tracker issue and its tag, and which issue must land first.
- `### Approach` states the chosen design and names the rejected alternatives with the reason.
- `### Implementation notes` records conventions, constraints and the files to create or modify.
- `### Testing` names the tests and their level (unit, Mockito, Spring slice).
- Each `## Acceptance Criteria` bullet is a testable `- [ ]` statement. The item is done when every
  box
  can be ticked.

A short excerpt of a finished draft, from `tasks/draft-events-directory-search.md`, shows the level
of detail expected:

```markdown
- `endurancetrio-app/src/main/java/com/endurancetrio/app/event/web/EventWebController.java`: the
  `getEvents(...)` method serves the searchable directory at `/{language:en|pt}/events`.

- [ ] A free-text search field filters events by title (accent- and case-insensitive partial match).
```

### 9. Validate

```shell
python3 .agents/skills/draft-backlog-item/scripts/check-backlog-draft.py \
  --file tasks/draft-<N>-<slug>.md
```

Fix every `ERROR` and review every `WARNING`. When the checker itself has been edited, also run
`python3 .agents/skills/draft-backlog-item/scripts/check-backlog-draft.py --self-test`, which must
pass before the checker is trusted.

### 10. Clean up and report

Once the draft validates, delete `/tmp/opencode/refine-N.md`. Then report:

- the draft path;
- the target repository and its `repo:*` label;
- the source issue number, URL and its verified Inbox status;
- a summary of the questions asked and the answers received;
- the checker result;
- an explicit statement that nothing was written to GitHub and no commit was created;
- a reminder that the draft is temporary and must be deleted once its content is moved into the
  issue body;
- a pointer that the next step is `publish-backlog-draft` once the draft is approved.

If the refinement is blocked, do not write the draft. Report the open questions and stop.

## Deliverables

- One validated draft at `tasks/draft-<N>-<slug>.md`, following
  `.github/ISSUE_TEMPLATE/backlog-item.md`, with exactly one `repo:*` label and a matching target
  line as the first line of `## Description`.
- A refinement that left no open question, with each decision recorded in the draft.
- Cross-repository work split into linked issues, with the community issue blocked by the tracker
  issue and `tracker-vX.Y.Z` tag in `### Dependencies`.
- A clean checker run, or a clear list of remaining warnings with reasons.
- No changes to the planning repository, no issue edits, no status changes, no commits.
