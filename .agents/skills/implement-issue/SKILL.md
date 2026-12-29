---
name: implement-issue
description: Implement a planning issue that is in Ready or In Progress on the EnduranceTrio Planning board, in the repository named by its repo:* label. Supports full-issue or per-subtask implementation, build verification, commits via commit-staged, and pull requests via create-pull-request. Moves Ready to In Progress and assigns the issue on first use.
---

# Implement a planning issue

Use this skill when the user says "Implement planning issue #N" (or gives the issue URL)
and the issue's Status on the
[EnduranceTrio Planning board](https://github.com/orgs/endurancetrio/projects/1) is **Ready** or
**In Progress**. The issue body is the only specification.

The skill owns the Ready/In Progress phase of the lifecycle: it verifies the preconditions,
moves the issue to In Progress, assigns it, drives the implementation (full issue or one
sub-task at a time), verifies the build, and hands commits and pull requests to the
existing `commit-staged` and `create-pull-request` skills. It never writes application
code on its own behalf beyond what the agent produces under its guidance.

## Hard rules

- **Ready or In Progress only.** An issue in Inbox, Backlog or Done is refused. A Backlog
  issue is not promoted automatically: tell the user to move it to Ready first (after
  `publish-backlog-draft`).
- **Target repository must match the checkout.** The `repo:*` label names the repository
  where the work lands. If it does not match `origin`, stop and tell the user which
  repository to open. Never edit a different repository from this session.
- **Clean tree required.** Stop if there are uncommitted changes or an in-progress
  merge, rebase, cherry-pick, revert or bisect.
- **The issue is the spec.** Never invent behaviour, paths, or acceptance criteria. If
  the issue is silent or ambiguous, ask before coding.
- **Honour the sub-task breakdown.** When `### Implementation notes` contains an ordered
  list, offer **full issue** versus **one named sub-task** before coding. When it
  records `No independently committable split is feasible:`, treat the whole issue as one
  unit.
- **Build before commit.** Run the build and observe the result. Never commit or open a
  pull request on an unverified or red build, and never claim a result that was not
  observed in this session.
- **Delegate git and GitHub publishing.** Commits go through `commit-staged`; pull
  requests go through `create-pull-request`. Do not reimplement staging, committing,
  pushing or PR creation here.
- **Status move is one-way and limited.** Ready becomes In Progress on the first
  implementation step, and the issue is assigned to the calling user. The skill never
  moves an issue to Done (that follows a merged pull request) and never closes it.
- **No staging.** Staging remains the user's responsibility, per `commit-staged`.
- **No push or merge** unless `create-pull-request` performs it with the user's approval.

## Input

Exactly one of:

- `#N`
- `https://github.com/endurancetrio/endurancetrio-planning/issues/N`

Any other form (another repository, a pull request, a bare number, a project URL) is
rejected: ask the user to restate the reference. The source repository and board are
fixed: issue repository `endurancetrio/endurancetrio-planning`, organisation
`endurancetrio`, project #1.

## Repository map

| Label            | Target repository                            |
|------------------|----------------------------------------------|
| `repo:planning`  | `endurancetrio/endurancetrio-planning`       |
| `repo:tracker`   | `EnduranceCode/endurancetrio-tracker`        |
| `repo:community` | `EnduranceCode/endurancetrio-community`      |
| `repo:extended`  | `endurancetrio/endurancetrio-extended`       |
| `repo:workbench` | `endurancetrio/endurancetrio-data-workbench` |

## Procedure

### 1. Validate the input and fetch the issue

```shell
gh issue view N -R endurancetrio/endurancetrio-planning \
  --json number,title,body,labels,state,assignees,url
```

Stop if the issue is not `OPEN`.

### 2. Verify the Status is Ready or In Progress

Page through the board with the shipped query (same as `draft-backlog-item`):

```shell
jq -n --argjson after null --rawfile q .agents/skills/draft-backlog-item/scripts/project-items.graphql \
  '{query:$q, variables:{after:$after}}' | gh api graphql --input -
```

Follow `endCursor` until `hasNextPage` is false. Find the node whose `content.number`
equals `N` and read its `Status` field. The value must be `Ready` or `In Progress`.
Otherwise stop and explain:

- `Inbox` or `Backlog`: the issue is not implementable yet. For `Backlog`, tell the
  user to move it to `Ready` (after `publish-backlog-draft`); for `Inbox`, triage first.
- `Done`: already implemented; ask whether the user wants a follow-up issue instead.

Record the item's `id` as `ITEM_ID` for the status move in step 5.

### 3. Verify the target repository matches the checkout

Read the single `repo:*` label from the issue. Map it with the table above. Then:

```shell
git remote get-url origin
```

If the remote does not point at the mapped repository, stop and tell the user which
repository to open. Do not proceed in this checkout.

### 4. Verify the working tree is clean

```shell
git status --short --branch
git rev-parse HEAD
```

Stop if `git status` shows a merge, rebase, cherry-pick, revert or bisect in
progress, if `git ls-files -u` is non-empty, or if there are uncommitted changes.
When the tree is dirty because a previous sub-task is half-finished, ask the user
how to proceed instead of discarding work.

### 5. Assign and move to In Progress (first run only)

Skip this step when the Status is already `In Progress` and the issue is already
assigned to the calling user.

When the Status is `Ready`:

1. Assign the issue to the calling user:

   ```shell
   gh issue edit N -R endurancetrio/endurancetrio-planning --add-assignee @me
   ```

2. Resolve the project, field and option IDs:

   ```shell
   PROJECT_ID=$(gh project view 1 --owner endurancetrio --format json --jq .id)
   STATUS_FIELD_ID=$(gh project field-list 1 --owner endurancetrio --format json \
     --jq '.fields[] | select(.name=="Status") | .id')
   IN_PROGRESS_OPTION_ID=$(gh project field-list 1 --owner endurancetrio --format json \
     --jq '.fields[] | select(.name=="Status") | .options[] | select(.name=="In Progress") | .id')
   ```

3. Move the item:

   ```shell
   gh project item-edit --id "$ITEM_ID" \
     --project-id "$PROJECT_ID" \
     --field-id "$STATUS_FIELD_ID" \
     --single-select-option-id "$IN_PROGRESS_OPTION_ID"
   ```

Report both writes, then continue. If the issue is already `In Progress` but assigned
to someone else, ask before reassigning.

### 6. Parse the sub-task breakdown

Extract the body of `### Implementation notes` from the issue. Collect the ordered
items matching `^\d+\.\s+.+`. A short Python check is enough:

```shell
python3 - <<'PY'
import re, sys
body = sys.stdin.read()
section = ""
in_notes = False
for line in body.splitlines():
    if line.strip().lower().startswith("### implementation notes"):
        in_notes = True
        continue
    if in_notes and line.strip().startswith("### "):
        break
    if in_notes:
        section += line + "\n"
items = re.findall(r"^\s*(\d+)\.\s+(.+)$", section, re.MULTILINE)
if "No independently committable split is feasible:" in section:
    print("SINGLE")
else:
    for n, text in items:
        print(f"{n}. {text.strip()}")
PY
```

Feed the issue body on stdin. If the result is `SINGLE` (or there are no numbered
items), treat the whole issue as one unit. Otherwise the numbered lines are the
sub-tasks.

### 7. Choose the scope

Only when sub-tasks exist, ask the user with the `question` tool:

- **Full issue** — implement every sub-task, then a single commit and (later) a single
  pull request.
- **Sub-task K** — implement only that sub-task, commit it on its own, and stop. The
  remaining sub-tasks are left for later invocations.

Record the choice. With no sub-tasks, proceed as **Full issue**.

### 8. Branch handling

Inspect the current branch:

```shell
git branch --show-current
git symbolic-ref refs/remotes/origin/HEAD 2>/dev/null
```

- If the current branch name already contains the issue number (for example
  `issue-42-...`), reuse it.
- If the tree is on the default branch (`master`) and is clean, propose creating
  `issue-<N>-<slug>` where `<slug>` is a short kebab-case form of the issue title.
  Create it only after the user confirms:

  ```shell
  git switch -c issue-<N>-<slug>
  ```

- Otherwise ask the user which branch to use. Never switch or create a branch without
  confirmation.

### 9. Implement the chosen scope

Read the issue once more in full (`## Description`, `### Scope`, `### Out of scope`,
`### Approach`, `### Implementation notes`, `### Testing`, `### Dependencies`,
`## Acceptance Criteria`). Then make the changes:

- Follow `AGENTS.md` for the target repository: module boundaries (`data` → `business` → `app`), service interface → `*Main`, controller `DomainAPI`/`*RestController` with `@EnduranceTrioRestController`, `@EnduranceTrioWebController` web controllers, web-layer route-order and service CRUD method ordering, DTO suffix rules, entity/DB naming conventions, Flyway naming and dual H2/PostgreSQL migrations with `DATABASE.md` registration, frontend style-guide and HTML formatting rules when touching the frontend, etc. In this repository, community-owned Flyway scripts are DDL only; tracker-domain code and migrations belong in the tracker repository.
- Respect `### Scope` and `### Out of scope` exactly. Do not touch files outside the
  scope unless the issue requires it.
- Respect `### Dependencies`: if a prerequisite issue is not merged yet, stop and
  report it rather than working around it.
- Add or update the tests named in `### Testing`, at the levels stated there.
- When the issue is silent on a point, ask rather than assume.

### 10. Build and test

Run the full build unless the user has already run it for this exact `HEAD` in this
session:

```shell
./mvnw clean install
```

Record the real outcome. For a single sub-task, at minimum run the affected tests and
a compile of the touched modules; the full build is still required before the final
pull request. If the build fails, fix the cause and rerun. Do not proceed to a
commit on a red build.

### 11. Commit handoff (delegated to `commit-staged`)

Tell the user exactly which files belong to this scope and ask them to stage only
those. Do not stage anything yourself. Then invoke the `commit-staged` skill, which
will:

1. Enforce the code conventions on the staged content.
2. Validate the commit message against `AGENTS.md` and recent history.
3. Require an explicit green light before committing.

In **per-subtask** mode, repeat steps 9–11 for each selected sub-task, one commit
per sub-task, each with its own review and approval. In **full** mode, steps 9–10
cover all sub-tasks and there is a single `commit-staged` pass.

### 12. Acceptance-criteria review

Print the issue's `## Acceptance Criteria` checklist verbatim and ask the user to
confirm each item is satisfied. Record any item that is not yet met and stop before
opening a pull request until it is resolved. Do not tick boxes on GitHub; the issue
remains the specification.

### 13. Pull request (user-initiated)

When the user asks to open or update a pull request, invoke `create-pull-request`,
which pushes the branch (if needed) and creates or updates the pull request against
`master` on `EnduranceCode/endurancetrio-community` (the `origin` remote). Never target
the `organization` remote. Reference the issue number (`#N`) in the description. The
full build must already have passed for this `HEAD`.

### 14. Report

Report:

- Issue number, URL and new Status (`In Progress`) and assignee.
- Scope implemented: `full` or `sub-task K of M`.
- Branch used and commit(s) created (from `commit-staged`'s verification).
- Build result actually observed.
- Acceptance criteria: met versus outstanding.
- A reminder that the issue moves to **Done** only after the pull request merges,
  and that closing it is the user's (or the merge's) step.
- An explicit statement of what was not done: no push, merge, tag or close unless
  `create-pull-request` performed a push with the user's approval.

## What this skill deliberately does not do

- Write or generate application code beyond what the agent produces under its
  guidance; it governs the process.
- Promote `Backlog` to `Ready`, close issues, or move an issue to `Done`.
- Operate on a repository other than the one named by the issue's `repo:*` label.
- Stage, commit, push or merge on its own; those are delegated to `commit-staged`
  and `create-pull-request`.

## Deliverables

- The issue is `In Progress` and assigned to the calling user after the first
  implementation step.
- The chosen scope is implemented and its tests pass.
- The build result for the committed `HEAD` is recorded.
- Commits follow `commit-staged`'s conventions and message rules, one per selected
  sub-task in per-subtask mode.
- Acceptance criteria are reviewed with the user before any pull request.
- No commit, push, merge or status change beyond Ready → In Progress happens without
  the user's explicit approval.
