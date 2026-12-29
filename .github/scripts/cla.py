#!/usr/bin/env python3
#
# Copyright (c) 2025-2026 Ricardo do Canto
#
# This file is part of the EnduranceTrio Tracker project.
#
# Licensed under the Functional Software License (FSL), Version 1.1, ALv2 Future License
# (the "License");
#
# You may not use this file except in compliance with the License. You may obtain a copy
# of the License at https://fsl.software/
#
# THE SOFTWARE IS PROVIDED "AS IS" AND WITHOUT WARRANTIES OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING WITHOUT LIMITATION WARRANTIES OF FITNESS FOR A PARTICULAR
# PURPOSE, MERCHANTABILITY, TITLE OR NON-INFRINGEMENT.
#
# IN NO EVENT WILL WE HAVE ANY LIABILITY TO YOU ARISING OUT OF OR RELATED TO THE
# SOFTWARE, INCLUDING INDIRECT, SPECIAL, INCIDENTAL OR CONSEQUENTIAL DAMAGES,
# EVEN IF WE HAVE BEEN INFORMED OF THEIR POSSIBILITY IN ADVANCE.
#

"""Check and record EnduranceTrio CLA acceptance using the GitHub REST API."""

from __future__ import annotations

import base64
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from typing import Any, Callable

CLA_VERSION = "1.0"
SIGNING_PHRASE = "I have read the CLA Document and I hereby sign the CLA"
RECHECK_PHRASE = "recheck"
ALLOWLIST = frozenset({"endurancecode"})
SIGNATURES_PATH = "signatures/version1/cla.json"
SIGNATURES_BRANCH = "cla-signatures"
API_ROOT = "https://api.github.com"


def is_signing_comment(body: str) -> bool:
    """Return whether a comment body is exactly the designated signing phrase."""
    return body == SIGNING_PHRASE


def is_recheck_comment(body: str) -> bool:
    """Return whether a comment body is exactly the recheck command."""
    return body == RECHECK_PHRASE


def is_contributor(login: str | None, contributor_logins: set[str]) -> bool:
    """Match a GitHub commenter to a linked commit author, case-insensitively."""
    return bool(login) and login.casefold() in {
        author.casefold() for author in contributor_logins
    }


def is_allowlisted(login: str | None) -> bool:
    """Return whether a linked login bypasses the signature requirement."""
    return bool(login) and login.casefold() in ALLOWLIST


def signature_covers(
    login: str | None,
    signatures: list[dict[str, Any]],
    version: str,
    document_revision: str,
) -> bool:
    """Check allowlisting or a signature for the exact agreement revision."""
    if not login:
        return False
    if is_allowlisted(login):
        return True
    return any(
        str(signature.get("github_login", "")).casefold() == login.casefold()
        and signature.get("cla_version") == version
        and signature.get("document_revision") == document_revision
        for signature in signatures
    )


def merge_signature_records(
    existing: list[dict[str, Any]], additions: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """Merge signatures by comment id so retries and concurrent writes are idempotent."""
    merged = list(existing)
    seen = {str(record.get("comment_id")) for record in existing}
    for record in additions:
        comment_id = str(record["comment_id"])
        if comment_id not in seen:
            merged.append(record)
            seen.add(comment_id)
    return merged


class SignatureConflict(Exception):
    """The signature branch changed between reading and writing its record."""

    def __init__(self, message: str = "Signature record changed") -> None:
        super().__init__(message)


def update_signature_records(
    read: Callable[[], tuple[list[dict[str, Any]], str | None]],
    write: Callable[[list[dict[str, Any]], str | None], None],
    additions: list[dict[str, Any]],
    attempts: int = 8,
) -> list[dict[str, Any]]:
    """Serialize writes with a SHA compare-and-swap and retry concurrent updates."""
    for attempt in range(attempts):
        existing, revision = read()
        merged = merge_signature_records(existing, additions)
        if merged == existing:
            return existing
        try:
            write(merged, revision)
            return merged
        except SignatureConflict:
            if attempt == attempts - 1:
                raise
    raise SignatureConflict("Could not update the signature record")


class GitHub:
    """Small standard-library-only GitHub REST API client."""

    def __init__(self, repository: str, token: str) -> None:
        self.repository = repository
        self.token = token

    @staticmethod
    def _safe_api_url(path: str) -> str:
        if not path.startswith("/"):
            raise RuntimeError("Unsupported GitHub API path")
        url = urllib.parse.urlsplit(API_ROOT + path)
        if url.scheme != "https" or url.netloc != "api.github.com":
            raise RuntimeError("Unsupported GitHub API URL")
        return urllib.parse.urlunsplit(url)

    def request(
        self, method: str, path: str, payload: dict[str, Any] | None = None
    ) -> Any:
        body = json.dumps(payload).encode() if payload is not None else None
        url = self._safe_api_url(path)
        request = urllib.request.Request(
            url,
            data=body,
            method=method,
            headers={
                "Accept": "application/vnd.github+json",
                "Authorization": f"Bearer {self.token}",
                "Content-Type": "application/json",
                "X-GitHub-Api-Version": "2022-11-28",
                "User-Agent": "EnduranceTrio-CLA",
            },
        )
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                if response.status == 204:
                    return None
                return json.loads(response.read())
        except urllib.error.HTTPError as error:
            if error.code == 404:
                return None
            if error.code in {409, 422}:
                raise SignatureConflict(error.read().decode(errors="replace")) from error
            raise RuntimeError(
                f"GitHub API {method} {path} failed with HTTP {error.code}: "
                f"{error.read().decode(errors='replace')}"
            ) from error

    def get(self, path: str) -> Any:
        return self.request("GET", path)

    def paginate(self, path: str) -> list[dict[str, Any]]:
        results: list[dict[str, Any]] = []
        separator = "&" if "?" in path else "?"
        page_path = f"{path}{separator}per_page=100"
        while page_path:
            page = self.get(page_path)
            if not isinstance(page, list):
                raise RuntimeError(f"Expected a list from GitHub API: {page_path}")
            results.extend(page)
            if len(page) < 100:
                break
            page_number = int(
                urllib.parse.parse_qs(urllib.parse.urlparse(page_path).query)
                .get("page", ["1"])[0]
            )
            base_path = page_path.split("&page=", 1)[0]
            page_path = f"{base_path}&page={page_number + 1}"
        return results

    def repo_path(self, path: str) -> str:
        clean_path = path.lstrip("/")
        if not clean_path:
            return f"/repos/{self.repository}"
        return f"/repos/{self.repository}/{clean_path}"

    @staticmethod
    def _pull_number(number: int) -> int:
        pull_number = int(number)
        if pull_number < 1:
            raise RuntimeError("Invalid pull request number")
        return pull_number

    def pull(self, number: int) -> dict[str, Any]:
        pull_number = self._pull_number(number)
        result = self.get(self.repo_path(f"pulls/{pull_number}"))
        if not result:
            raise RuntimeError(f"Pull request #{pull_number} could not be found")
        return result

    def pull_commits(self, number: int) -> list[dict[str, Any]]:
        pull_number = self._pull_number(number)
        return self.paginate(self.repo_path(f"pulls/{pull_number}/commits"))

    def pull_comments(self, number: int) -> list[dict[str, Any]]:
        pull_number = self._pull_number(number)
        return self.paginate(self.repo_path(f"issues/{pull_number}/comments"))

    def repository_info(self) -> dict[str, Any]:
        result = self.get(self.repo_path(""))
        if not result:
            raise RuntimeError("Repository metadata could not be read")
        return result

    def default_branch_revision(self) -> tuple[str, str, str]:
        repository = self.repository_info()
        branch = repository["default_branch"]
        document = self.get(
            self.repo_path(
                "contents/CLA.md?"
                + urllib.parse.urlencode({"ref": branch})
            )
        )
        if not document:
            raise RuntimeError("CLA.md is not present on the default branch")
        document_revision = document["sha"]
        commits = self.paginate(
            self.repo_path(
                "commits?"
                + urllib.parse.urlencode({"path": "CLA.md"})
            )
        )
        if not commits:
            raise RuntimeError("Could not identify the immutable CLA document revision")
        return document_revision, commits[0]["sha"], commits[0]["commit"]["committer"]["date"]

    def read_signature_record(self) -> tuple[list[dict[str, Any]], str | None]:
        response = self.get(
            self.repo_path(
                f"contents/{SIGNATURES_PATH}?"
                + urllib.parse.urlencode({"ref": SIGNATURES_BRANCH})
            )
        )
        if not response:
            return [], None
        content = base64.b64decode(response["content"]).decode("utf-8")
        parsed = json.loads(content)
        if parsed.get("schema_version") != 1 or not isinstance(
            parsed.get("signatures"), list
        ):
            raise RuntimeError("The signature record has an unsupported format")
        return parsed["signatures"], response["sha"]

    def write_signature_record(
        self, signatures: list[dict[str, Any]], revision: str | None
    ) -> None:
        record = {"schema_version": 1, "signatures": signatures}
        payload: dict[str, Any] = {
            "branch": SIGNATURES_BRANCH,
            "content": base64.b64encode(
                (json.dumps(record, indent=2, sort_keys=True) + "\n").encode()
            ).decode(),
            "message": "Record CLA acceptance",
        }
        if revision is not None:
            payload["sha"] = revision
        self.request(
            "PUT",
            self.repo_path(f"contents/{SIGNATURES_PATH}"),
            payload,
        )

    def create_check(self, head_sha: str, title: str) -> int:
        response = self.request(
            "POST",
            self.repo_path("check-runs"),
            {
                "name": "CLA Assistant",
                "head_sha": head_sha,
                "status": "in_progress",
                "started_at": datetime.now().astimezone().isoformat(),
                "output": {"title": title, "summary": "Checking contributor CLA status."},
            },
        )
        return int(response["id"])

    def complete_check(
        self,
        check_id: int,
        conclusion: str,
        title: str,
        summary: str,
    ) -> None:
        self.request(
            "PATCH",
            self.repo_path(f"check-runs/{check_id}"),
            {
                "status": "completed",
                "completed_at": datetime.now().astimezone().isoformat(),
                "conclusion": conclusion,
                "output": {"title": title, "summary": summary},
            },
        )


def author_logins(commits: list[dict[str, Any]]) -> set[str]:
    """Return linked GitHub logins from the pull request's commit list."""
    return {
        commit["author"]["login"]
        for commit in commits
        if commit.get("author") and commit["author"].get("login")
    }


def evaluate_commits(
    commits: list[dict[str, Any]],
    signatures: list[dict[str, Any]],
    document_revision: str,
) -> tuple[bool, list[str]]:
    """Evaluate every commit author; commits without linked accounts remain unsigned."""
    missing: list[str] = []
    for commit in commits:
        author = commit.get("author")
        login = author.get("login") if author else None
        if signature_covers(login, signatures, CLA_VERSION, document_revision):
            continue
        sha = commit.get("sha", "unknown")[:8]
        missing.append(f"{login or 'Unlinked commit author'} (`{sha}`)")
    return not missing, missing


def write_summary(summary: str) -> None:
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary_path:
        with open(summary_path, "a", encoding="utf-8") as file:
            file.write(summary + "\n")
    print(summary)


def document_link(repository: str, commit_sha: str) -> str:
    return f"https://github.com/{repository}/blob/{commit_sha}/CLA.md"


def run_pull_request_check(api: GitHub, event: dict[str, Any]) -> int:
    pull = event["pull_request"]
    number = int(pull["number"])
    document_revision, document_commit, _ = api.default_branch_revision()
    signatures, _ = api.read_signature_record()
    commits = api.pull_commits(number)
    passed, missing = evaluate_commits(commits, signatures, document_revision)
    link = document_link(api.repository, document_commit)
    if passed:
        write_summary(
            f"All linked commit authors are allowlisted or have signed CLA "
            f"{CLA_VERSION} ({document_revision}). [View the immutable CLA revision]"
            f"({link})."
        )
        return 0
    lines = "\n".join(f"- {author}" for author in missing)
    write_summary(
        f"### CLA signature required\n\n"
        f"Unsigned contributors or unlinked commit authors:\n\n{lines}\n\n"
        f"Read [CLA {CLA_VERSION} at its immutable revision]({link}), then post the exact "
        f"signing phrase from the GitHub account linked to Your commits. Unlinked authors "
        f"must link their commits to a GitHub account. The `recheck` comment reruns this check."
    )
    return 1


def signature_candidate(
    comment: dict[str, Any],
    contributor_logins: set[str],
    existing: list[dict[str, Any]],
    repository_id: int,
    pull_number: int,
    document_revision: str,
    document_commit: str,
    document_changed_at: str,
    repository: str,
) -> dict[str, Any] | None:
    """Build one signature only for an exact, eligible, unrecorded comment."""
    if not is_signing_comment(comment.get("body", "")):
        return None
    user = comment.get("user") or {}
    login = user.get("login")
    if not is_contributor(login, contributor_logins):
        return None
    if comment.get("created_at", "") < document_changed_at:
        return None
    if str(comment.get("id")) in {str(record.get("comment_id")) for record in existing}:
        return None
    return {
        "github_login": login,
        "github_user_id": int(user["id"]),
        "comment_id": int(comment["id"]),
        "timestamp": comment["created_at"],
        "repository_id": repository_id,
        "pull_request_number": pull_number,
        "cla_version": CLA_VERSION,
        "document_revision": document_revision,
        "document_commit": document_commit,
        "document_url": document_link(repository, document_commit),
    }


def process_signatures(
    api: GitHub,
    pull_number: int,
    comments: list[dict[str, Any]],
    commits: list[dict[str, Any]],
    repository_id: int,
    document_revision: str,
    document_commit: str,
    document_changed_at: str,
) -> list[dict[str, Any]]:
    contributors = author_logins(commits)
    additions: list[dict[str, Any]] = []

    def read() -> tuple[list[dict[str, Any]], str | None]:
        return api.read_signature_record()

    def write(records: list[dict[str, Any]], revision: str | None) -> None:
        api.write_signature_record(records, revision)

    existing, _ = read()
    for comment in comments:
        candidate = signature_candidate(
            comment,
            contributors,
            existing + additions,
            repository_id,
            pull_number,
            document_revision,
            document_commit,
            document_changed_at,
            api.repository,
        )
        if candidate:
            additions.append(candidate)
    if not additions:
        return existing
    return update_signature_records(read, write, additions)


def run_comment_action(api: GitHub, event: dict[str, Any]) -> int:
    comment = event.get("comment", {})
    body = comment.get("body", "")
    if not is_signing_comment(body) and not is_recheck_comment(body):
        return 0
    issue = event.get("issue", {})
    if not issue.get("pull_request"):
        return 0

    pull_number = int(issue["number"])
    pull = api.pull(pull_number)
    head_sha = pull["head"]["sha"]
    document_revision, document_commit, document_changed_at = (
        api.default_branch_revision()
    )
    signatures, _ = api.read_signature_record()
    commits = api.pull_commits(pull_number)
    if is_signing_comment(body):
        comments = api.pull_comments(pull_number)
        repository = api.repository_info()
        signatures = process_signatures(
            api,
            pull_number,
            comments,
            commits,
            int(repository["id"]),
            document_revision,
            document_commit,
            document_changed_at,
        )
    passed, missing = evaluate_commits(commits, signatures, document_revision)
    check_id = api.create_check(head_sha, "CLA Assistant")
    if passed:
        summary = (
            f"All linked commit authors are allowlisted or signed CLA {CLA_VERSION} "
            f"({document_revision}). [View the immutable CLA revision]"
            f"({document_link(api.repository, document_commit)})."
        )
        api.complete_check(check_id, "success", "CLA requirements satisfied", summary)
        return 0
    missing_text = "\n".join(f"- {author}" for author in missing)
    summary = (
        f"Unsigned contributors or unlinked commit authors:\n\n{missing_text}\n\n"
        f"See [CLA {CLA_VERSION} at its immutable revision]"
        f"({document_link(api.repository, document_commit)})."
    )
    api.complete_check(check_id, "failure", "CLA signature required", summary)
    return 1


def load_event() -> dict[str, Any]:
    event_path = os.environ.get("GITHUB_EVENT_PATH")
    if not event_path:
        raise RuntimeError("GITHUB_EVENT_PATH is not set")
    with open(event_path, encoding="utf-8") as file:
        event = json.load(file)
    if not isinstance(event, dict):
        raise RuntimeError("GitHub event payload must be a JSON object")
    return event


def main() -> int:
    if len(sys.argv) != 2 or sys.argv[1] not in {"check", "comment"}:
        print("Usage: cla.py check|comment", file=sys.stderr)
        return 2
    repository = os.environ.get("GITHUB_REPOSITORY")
    token = os.environ.get("GITHUB_TOKEN")
    if not repository or not token:
        print("GITHUB_REPOSITORY and GITHUB_TOKEN are required", file=sys.stderr)
        return 2
    api = GitHub(repository, token)
    event = load_event()
    try:
        if sys.argv[1] == "check":
            return run_pull_request_check(api, event)
        return run_comment_action(api, event)
    except Exception as error:  # Fail closed on API, data, and concurrency errors.
        print(f"CLA workflow failed closed: {error}", file=sys.stderr)
        raise


if __name__ == "__main__":
    raise SystemExit(main())
