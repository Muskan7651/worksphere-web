from typing import Any, Dict, List, Optional


class PipelineError(ValueError):
    """Safe error for CI/CD gate and rollback validation without exposing internals."""


REQUIRED_PIPELINE_STAGES = [
    "lint_and_typecheck",
    "unit_and_integration_tests",
    "security_and_dependency_scan",
    "docker_build_and_registry_publish",
    "staging_deploy",
    "production_deploy",
    "rollback",
]


def validate_pipeline_stages(stages: List[str]) -> Dict[str, Any]:
    normalized = [s.strip().lower() for s in stages if s and s.strip()]
    missing = [stage for stage in REQUIRED_PIPELINE_STAGES if stage not in normalized]
    if missing:
        raise PipelineError(f"Missing required CI/CD stages: {', '.join(missing)}")
    return {
        "status": "valid",
        "stage_count": len(normalized),
        "stages": normalized,
    }


def evaluate_deployment_gate(
    target_environment: str,
    passed_checks: List[str],
    manual_approval_granted: bool = False,
) -> Dict[str, Any]:
    env = (target_environment or "").strip().lower()
    if env not in {"staging", "production"}:
        raise PipelineError(f"Unsupported deployment environment: {target_environment}")

    checks = {c.strip().lower() for c in passed_checks if c and c.strip()}
    base_required = {"lint", "typecheck", "tests", "security_scan", "image_built"}
    missing_checks = sorted(list(base_required - checks))
    if missing_checks:
        raise PipelineError(f"Deployment blocked; failed or missing checks: {', '.join(missing_checks)}")

    if env == "production":
        if "staging_verified" not in checks:
            raise PipelineError("Production release requires verified staging deployment")
        if not manual_approval_granted:
            raise PipelineError("Production release blocked: manual environment approval required")

    return {
        "status": "approved_for_deploy",
        "environment": env,
        "verified_checks": sorted(list(checks)),
    }


def plan_rollback(
    current_release: str,
    target_release: Optional[str],
    reason: str,
) -> Dict[str, Any]:
    curr = (current_release or "").strip()
    prev = (target_release or "").strip()
    why = (reason or "").strip()
    if not curr or not prev:
        raise PipelineError("Both current_release and target_release are required for rollback")
    if curr == prev:
        raise PipelineError("Rollback target_release must differ from current_release")
    if len(why) < 5:
        raise PipelineError("Rollback reason must be at least 5 characters")

    return {
        "status": "rollback_ready",
        "from_release": curr,
        "to_release": prev,
        "reason": why,
    }