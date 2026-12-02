import re
from typing import Any, Dict, List


class CollaborationError(ValueError):
    """Safe validation error for Git collaboration policies without exposing internals."""


BRANCH_PATTERN = re.compile(r"^(feat|fix|docs|chore|refactor|test)/[a-z0-9][a-z0-9-]{2,60}$")
CONVENTIONAL_COMMIT_PATTERN = re.compile(
    r"^(feat|fix|docs|chore|refactor|test|ci)(\([a-z0-9_-]+\))?: .{5,120}$"
)
PROTECTED_BRANCHES = {"main", "master", "production"}


def validate_branch_name(branch_name: str) -> Dict[str, Any]:
    cleaned = (branch_name or "").strip()
    if not cleaned:
        raise CollaborationError("Branch name is required")
    if cleaned in PROTECTED_BRANCHES:
        raise CollaborationError(f"Direct work on protected branch '{cleaned}' is disallowed")
    if not BRANCH_PATTERN.match(cleaned):
        raise CollaborationError(
            "Branch name must follow '<type>/<kebab-case-slug>' (e.g., feat/user-auth)"
        )
    branch_type, slug = cleaned.split("/", 1)
    return {"status": "valid", "branch": cleaned, "type": branch_type, "slug": slug}


def validate_commit_message(message: str) -> Dict[str, Any]:
    first_line = (message or "").strip().splitlines()[0] if (message or "").strip() else ""
    if not first_line:
        raise CollaborationError("Commit message cannot be empty")
    if not CONVENTIONAL_COMMIT_PATTERN.match(first_line):
        raise CollaborationError(
            "Commit message must follow '<type>: <meaningful description>' (min 5 chars)"
        )
    return {"status": "valid", "header": first_line}


def validate_pr_checklist(
    source_branch: str,
    target_branch: str,
    completed_checks: List[str],
    has_conflict_markers: bool = False,
) -> Dict[str, Any]:
    branch_info = validate_branch_name(source_branch)
    target = (target_branch or "").strip()
    if target not in {"main", "develop"}:
        raise CollaborationError(f"Unsupported PR target branch: {target_branch}")
    if has_conflict_markers:
        raise CollaborationError("Unresolved merge conflict markers detected in pull request")

    required_checks = {"tests_passed", "codeowners_reviewed", "docs_updated"}
    provided = {c.strip().lower() for c in completed_checks if c and c.strip()}
    missing = sorted(list(required_checks - provided))
    if missing:
        raise CollaborationError(f"Missing required PR checklist items: {', '.join(missing)}")

    return {
        "status": "ready_to_merge",
        "source_branch": branch_info["branch"],
        "target_branch": target,
        "verified_checks": sorted(list(provided)),
    }