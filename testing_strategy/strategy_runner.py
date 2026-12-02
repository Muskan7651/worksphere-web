from typing import Any, Dict, List


class StrategyError(ValueError):
    """Safe testing strategy error without leaking internals or credentials."""


REQUIRED_TEST_LAYERS = [
    "frontend_component",
    "node_unit_api",
    "python_unit",
    "db_integration",
    "playwright_e2e",
]

ROLE_PERMISSIONS: Dict[str, set[str]] = {
    "viewer": {"read_board", "view_report"},
    "member": {"read_board", "view_report", "create_task", "edit_own_task"},
    "admin": {"read_board", "view_report", "create_task", "edit_own_task", "manage_members", "delete_task"},
}


def verify_tenant_isolation(actor_tenant_id: str, resource_tenant_id: str) -> Dict[str, Any]:
    actor_tid = (actor_tenant_id or "").strip()
    resource_tid = (resource_tenant_id or "").strip()
    if not actor_tid or not resource_tid:
        raise StrategyError("Both actor_tenant_id and resource_tenant_id are required")
    if actor_tid != resource_tid:
        raise StrategyError("Cross-tenant access denied: tenant isolation boundary violated")
    return {
        "status": "isolated_ok",
        "tenant_id": actor_tid,
    }


def check_permission(role: str, action: str) -> Dict[str, Any]:
    normalized_role = (role or "").strip().lower()
    normalized_action = (action or "").strip().lower()
    if normalized_role not in ROLE_PERMISSIONS:
        raise StrategyError(f"Unknown or unauthorized role: {role}")
    if not normalized_action:
        raise StrategyError("Action is required for authorization check")
    if normalized_action not in ROLE_PERMISSIONS[normalized_role]:
        raise StrategyError(f"Authorization denied for role '{normalized_role}' on action '{normalized_action}'")
    return {
        "status": "authorized",
        "role": normalized_role,
        "action": normalized_action,
    }


def detect_concurrent_edit(expected_version: int, current_version: int) -> Dict[str, Any]:
    if not isinstance(expected_version, int) or isinstance(expected_version, bool) or expected_version < 1:
        raise StrategyError("expected_version must be a positive integer")
    if not isinstance(current_version, int) or isinstance(current_version, bool) or current_version < 1:
        raise StrategyError("current_version must be a positive integer")
    if expected_version != current_version:
        raise StrategyError(
            f"Concurrent edit conflict: expected version {expected_version}, found {current_version}"
        )
    return {
        "status": "no_conflict",
        "next_version": current_version + 1,
    }


def evaluate_job_retry(attempt: int, max_attempts: int = 3, transient_error: bool = True) -> Dict[str, Any]:
    if not isinstance(attempt, int) or isinstance(attempt, bool) or attempt < 1:
        raise StrategyError("attempt must be a positive integer")
    if not isinstance(max_attempts, int) or isinstance(max_attempts, bool) or max_attempts < 1:
        raise StrategyError("max_attempts must be a positive integer")
    if not transient_error:
        raise StrategyError("Non-transient failure will not be retried; moved to dead-letter handling")
    if attempt > max_attempts:
        raise StrategyError(f"Retry budget exhausted ({attempt}/{max_attempts})")

    backoff_seconds = min(2 ** (attempt - 1), 30)
    return {
        "status": "retry_scheduled",
        "attempt": attempt,
        "max_attempts": max_attempts,
        "backoff_seconds": backoff_seconds,
    }


def evaluate_test_suite(layer_results: Dict[str, Dict[str, int]]) -> Dict[str, Any]:
    if not isinstance(layer_results, dict) or not layer_results:
        raise StrategyError("layer_results must be a non-empty dictionary")

    missing_layers = [layer for layer in REQUIRED_TEST_LAYERS if layer not in layer_results]
    if missing_layers:
        raise StrategyError(f"Missing required test layers: {', '.join(missing_layers)}")

    total_passed = 0
    total_failed = 0
    for layer in REQUIRED_TEST_LAYERS:
        stats = layer_results[layer]
        passed = stats.get("passed", -1)
        failed = stats.get("failed", -1)
        if not isinstance(passed, int) or isinstance(passed, bool) or passed < 0:
            raise StrategyError(f"Invalid passed count for layer '{layer}'")
        if not isinstance(failed, int) or isinstance(failed, bool) or failed < 0:
            raise StrategyError(f"Invalid failed count for layer '{layer}'")
        if failed > 0:
            raise StrategyError(f"Test suite failed in layer '{layer}' ({failed} failures)")
        total_passed += passed
        total_failed += failed

    return {
        "status": "passed",
        "layers_verified": len(REQUIRED_TEST_LAYERS),
        "total_passed": total_passed,
        "total_failed": total_failed,
    }