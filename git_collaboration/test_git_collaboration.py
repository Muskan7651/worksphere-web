from pathlib import Path
import unittest

from git_collaboration.workflow_validator import (
    CollaborationError,
    validate_branch_name,
    validate_commit_message,
    validate_pr_checklist,
)


class TestGitCollaboration(unittest.TestCase):
    def test_main_success_path_branch_commit_pr_and_templates(self):
        branch_res = validate_branch_name("feat/assessment-10-git-collaboration")
        self.assertEqual(branch_res["status"], "valid")
        self.assertEqual(branch_res["type"], "feat")

        commit_res = validate_commit_message(
            "feat(collab): add branch naming, commit rules, and PR checklist"
        )
        self.assertEqual(commit_res["status"], "valid")

        pr_res = validate_pr_checklist(
            source_branch="feat/assessment-10-git-collaboration",
            target_branch="main",
            completed_checks=["tests_passed", "codeowners_reviewed", "docs_updated"],
            has_conflict_markers=False,
        )
        self.assertEqual(pr_res["status"], "ready_to_merge")

        repo_root = Path(__file__).resolve().parent.parent
        for rel_path in (
            ".github/CODEOWNERS",
            ".github/PULL_REQUEST_TEMPLATE.md",
            ".github/ISSUE_TEMPLATE/bug_report.md",
            ".github/ISSUE_TEMPLATE/feature_request.md",
        ):
            self.assertTrue((repo_root / rel_path).exists(), f"{rel_path} must exist")

    def test_invalid_inputs_protected_branches_and_conflicts_raise_errors(self):
        with self.assertRaises(CollaborationError):
            validate_branch_name("main")

        with self.assertRaises(CollaborationError):
            validate_branch_name("Invalid Branch Name")

        with self.assertRaises(CollaborationError):
            validate_commit_message("wip")

        with self.assertRaises(CollaborationError):
            validate_pr_checklist(
                source_branch="feat/login-flow",
                target_branch="main",
                completed_checks=["tests_passed"],
                has_conflict_markers=True,
            )


if __name__ == "__main__":
    unittest.main()