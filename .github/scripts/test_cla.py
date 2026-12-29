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

"""Unit tests for the repository-maintained CLA workflow logic."""

from __future__ import annotations

import sys
import threading
import unittest
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).parent))

import cla


class ClaWorkflowTest(unittest.TestCase):
    def test_repo_path_omits_trailing_slash_for_empty_path(self) -> None:
        api = cla.GitHub("EnduranceCode/endurancetrio-community", "token")
        self.assertEqual("/repos/EnduranceCode/endurancetrio-community", api.repo_path(""))
        self.assertEqual(
            "/repos/EnduranceCode/endurancetrio-community/pulls/12",
            api.repo_path("/pulls/12"),
        )

    def test_signing_phrase_must_match_exactly(self) -> None:
        self.assertTrue(cla.is_signing_comment(cla.SIGNING_PHRASE))
        self.assertFalse(cla.is_signing_comment(cla.SIGNING_PHRASE + "\n"))
        self.assertFalse(cla.is_signing_comment(" " + cla.SIGNING_PHRASE))

    def test_recheck_must_match_exactly(self) -> None:
        self.assertTrue(cla.is_recheck_comment("recheck"))
        self.assertFalse(cla.is_recheck_comment("Recheck"))
        self.assertFalse(cla.is_recheck_comment("recheck please"))

    def test_commenter_must_match_a_linked_commit_author(self) -> None:
        self.assertTrue(cla.is_contributor("CONTRIBUTOR", {"contributor"}))
        self.assertFalse(cla.is_contributor("outsider", {"contributor"}))
        self.assertFalse(cla.is_contributor(None, {"contributor"}))

    def test_only_allowlisted_account_bypasses_signature(self) -> None:
        self.assertTrue(cla.signature_covers("EnduranceCode", [], "1.0", "doc"))
        self.assertFalse(cla.signature_covers("someone-else", [], "1.0", "doc"))

    def test_signature_is_linked_to_version_and_document_revision(self) -> None:
        record = {
            "github_login": "contributor",
            "cla_version": "1.0",
            "document_revision": "blob-1",
        }
        self.assertTrue(cla.signature_covers("CONTRIBUTOR", [record], "1.0", "blob-1"))
        self.assertFalse(cla.signature_covers("contributor", [record], "2.0", "blob-1"))
        self.assertFalse(cla.signature_covers("contributor", [record], "1.0", "blob-2"))

    def test_unlinked_commit_author_is_unsigned(self) -> None:
        passed, missing = cla.evaluate_commits(
            [{"sha": "1234567890", "author": None}], [], "blob"
        )
        self.assertFalse(passed)
        self.assertEqual(["Unlinked commit author (`12345678`)"], missing)

    def test_allowlisted_commit_author_passes_without_signature(self) -> None:
        passed, missing = cla.evaluate_commits(
            [{"sha": "1234567890", "author": {"login": "EnduranceCode"}}],
            [],
            "blob",
        )
        self.assertTrue(passed)
        self.assertEqual([], missing)

    def test_recheck_does_not_match_signing_phrase(self) -> None:
        self.assertTrue(cla.is_recheck_comment("recheck"))
        self.assertFalse(cla.is_signing_comment("recheck"))
        self.assertFalse(cla.is_recheck_comment(cla.SIGNING_PHRASE))

    def test_signature_candidate_requires_contributor_and_current_revision(self) -> None:
        comment = {
            "id": 8,
            "body": cla.SIGNING_PHRASE,
            "created_at": "2026-01-02T00:00:00Z",
            "user": {"id": 7, "login": "contributor"},
        }
        args: tuple[Any, ...] = (
            comment,
            {"contributor"},
            [],
            4,
            5,
            "blob",
            "commit",
            "2026-01-01T00:00:00Z",
            "EnduranceCode/endurancetrio-community",
        )
        candidate = cla.signature_candidate(*args)
        self.assertIsNotNone(candidate)
        assert candidate is not None
        self.assertEqual("1.0", candidate["cla_version"])
        self.assertEqual("blob", candidate["document_revision"])
        self.assertEqual(8, candidate["comment_id"])
        self.assertIsNone(
            cla.signature_candidate(
                comment,
                {"someone-else"},
                [],
                4,
                5,
                "blob",
                "commit",
                "2026-01-01T00:00:00Z",
                "EnduranceCode/endurancetrio-community",
            )
        )
        self.assertIsNone(
            cla.signature_candidate(
                comment,
                {"contributor"},
                [],
                4,
                5,
                "blob",
                "commit",
                "2026-01-03T00:00:00Z",
                "EnduranceCode/endurancetrio-community",
            )
        )

    def test_duplicate_comment_is_idempotent(self) -> None:
        record = {"comment_id": 1, "github_login": "contributor"}
        self.assertEqual([record], cla.merge_signature_records([record], [record]))

    def test_concurrent_updates_retry_without_losing_signatures(self) -> None:
        class FakeStore:
            def __init__(self) -> None:
                self.records: list[dict[str, Any]] = []
                self.revision = 0
                self.lock = threading.Lock()
                self.barrier = threading.Barrier(2)

            def read(self) -> tuple[list[dict[str, Any]], str]:
                with self.lock:
                    return list(self.records), str(self.revision)

            def write(
                self, records: list[dict[str, Any]], expected_revision: str | None
            ) -> None:
                # Both writers read the same initial revision before either commits.
                if self.revision == 0:
                    self.barrier.wait(timeout=2)
                with self.lock:
                    if str(self.revision) != expected_revision:
                        raise cla.SignatureConflict()
                    self.records = records
                    self.revision += 1

        store = FakeStore()
        errors: list[BaseException] = []

        def append(comment_id: int) -> None:
            try:
                cla.update_signature_records(
                    store.read,
                    store.write,
                    [{"comment_id": comment_id}],
                )
            except BaseException as error:
                errors.append(error)

        writers = [
            threading.Thread(target=append, args=(comment_id,))
            for comment_id in (101, 202)
        ]
        for writer in writers:
            writer.start()
        for writer in writers:
            writer.join(timeout=5)

        self.assertEqual([], errors)
        self.assertCountEqual([101, 202], [record["comment_id"] for record in store.records])

    def test_signing_comment_records_signature_and_checks_current_head(self) -> None:
        class FakeGitHub:
            repository = "EnduranceCode/endurancetrio-community"

            def __init__(self) -> None:
                self.signatures: list[dict[str, Any]] = []
                self.writes = 0
                self.checks: list[tuple[str, str, str]] = []

            def pull(self, number: int) -> dict[str, Any]:
                return {"head": {"sha": "current-head"}}

            def default_branch_revision(self) -> tuple[str, str, str]:
                return "document-blob", "document-commit", "2026-01-01T00:00:00Z"

            def read_signature_record(
                self,
            ) -> tuple[list[dict[str, Any]], str | None]:
                return list(self.signatures), "record-sha"

            def pull_commits(self, number: int) -> list[dict[str, Any]]:
                return [{"sha": "commit-sha", "author": {"login": "contributor"}}]

            def pull_comments(self, number: int) -> list[dict[str, Any]]:
                return [
                    {
                        "id": 99,
                        "body": cla.SIGNING_PHRASE,
                        "created_at": "2026-01-02T00:00:00Z",
                        "user": {"id": 77, "login": "contributor"},
                    }
                ]

            def repository_info(self) -> dict[str, Any]:
                return {"id": 123}

            def write_signature_record(
                self, signatures: list[dict[str, Any]], revision: str | None
            ) -> None:
                self.signatures = signatures
                self.writes += 1

            def create_check(self, head_sha: str, title: str) -> int:
                self.checks.append((head_sha, title, "in_progress"))
                return 42

            def complete_check(
                self, check_id: int, conclusion: str, title: str, summary: str
            ) -> None:
                self.checks[-1] = (self.checks[-1][0], title, conclusion)

        api = FakeGitHub()
        result = cla.run_comment_action(
            api,  # type: ignore[arg-type]
            {
                "comment": {
                    "body": cla.SIGNING_PHRASE,
                    "id": 99,
                },
                "issue": {"number": 12, "pull_request": {"url": "https://example.test"}},
            },
        )

        self.assertEqual(0, result)
        self.assertEqual(1, api.writes)
        self.assertEqual(99, api.signatures[0]["comment_id"])
        self.assertEqual("document-blob", api.signatures[0]["document_revision"])
        self.assertEqual(
            [("current-head", "CLA requirements satisfied", "success")], api.checks
        )

    def test_recheck_creates_fresh_check_without_signature_write(self) -> None:
        class FakeGitHub:
            repository = "EnduranceCode/endurancetrio-community"

            def __init__(self) -> None:
                self.checks: list[tuple[str, str, str]] = []
                self.reads = 0

            def pull(self, number: int) -> dict[str, Any]:
                return {"head": {"sha": "latest-head"}}

            def default_branch_revision(self) -> tuple[str, str, str]:
                return "document-blob", "document-commit", "2026-01-01T00:00:00Z"

            def read_signature_record(
                self,
            ) -> tuple[list[dict[str, Any]], str | None]:
                self.reads += 1
                return [], None

            def pull_commits(self, number: int) -> list[dict[str, Any]]:
                return [{"sha": "commit-sha", "author": {"login": "EnduranceCode"}}]

            def create_check(self, head_sha: str, title: str) -> int:
                self.checks.append((head_sha, title, "in_progress"))
                return 43

            def complete_check(
                self, check_id: int, conclusion: str, title: str, summary: str
            ) -> None:
                self.checks[-1] = (self.checks[-1][0], title, conclusion)

        api = FakeGitHub()
        result = cla.run_comment_action(
            api,  # type: ignore[arg-type]
            {
                "comment": {"body": "recheck", "id": 100},
                "issue": {"number": 12, "pull_request": {"url": "https://example.test"}},
            },
        )

        self.assertEqual(0, result)
        self.assertEqual(1, api.reads)
        self.assertEqual(
            [("latest-head", "CLA requirements satisfied", "success")], api.checks
        )


if __name__ == "__main__":
    unittest.main()
