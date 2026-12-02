from typing import Any, Dict, List


class DeploymentError(ValueError):
    """Safe production deployment validation error without exposing secrets or internals."""


REQUIRED_PROD_COMPONENTS = [
    "domain_and_https",
    "reverse_proxy",
    "restricted_database_access",
    "secrets_management",
    "backups_and_restore_verification",
    "health_checks_logs_monitoring",
]


def validate_domain_and_proxy(
    domain: str,
    https_enabled: bool = True,
    reverse_proxy_enabled: bool = True,
    secret_manager_configured: bool = True,
) -> Dict[str, Any]:
    clean_domain = (domain or "").strip().lower()
    if not clean_domain or "." not in clean_domain or " " in clean_domain:
        raise DeploymentError("Valid production domain name is required")
    if not https_enabled:
        raise DeploymentError("HTTPS/TLS must be enabled for production endpoints")
    if not reverse_proxy_enabled:
        raise DeploymentError("Reverse proxy must sit in front of application services")
    if not secret_manager_configured:
        raise DeploymentError("External secret manager must be configured; never hardcode secrets")

    return {
        "status": "ready",
        "domain": clean_domain,
        "https_enabled": True,
        "reverse_proxy_enabled": True,
        "secret_manager_configured": True,
    }


def validate_database_access(
    private_subnet_only: bool,
    tls_required: bool,
    least_privilege_user: bool,
    public_ip_exposed: bool = False,
) -> Dict[str, Any]:
    if public_ip_exposed:
        raise DeploymentError("Database must not expose a public IP in production")
    if not private_subnet_only:
        raise DeploymentError("Database access must be restricted to private network/VPC")
    if not tls_required:
        raise DeploymentError("Encrypted TLS connection to database is required")
    if not least_privilege_user:
        raise DeploymentError("Database runtime user must follow least-privilege permissions")

    return {
        "status": "restricted_ok",
        "private_subnet_only": True,
        "tls_required": True,
        "least_privilege_user": True,
    }


def verify_backup_and_restore(
    backup_id: str,
    automated_schedule: bool,
    restore_tested: bool,
    rpo_minutes: int = 15,
) -> Dict[str, Any]:
    clean_id = (backup_id or "").strip()
    if not clean_id:
        raise DeploymentError("backup_id is required for restore verification")
    if not automated_schedule:
        raise DeploymentError("Automated backups must be enabled before production launch")
    if not restore_tested:
        raise DeploymentError("Backup restore drill must be verified before signing off")
    if not isinstance(rpo_minutes, int) or isinstance(rpo_minutes, bool) or rpo_minutes < 1 or rpo_minutes > 1440:
        raise DeploymentError("rpo_minutes must be an integer between 1 and 1440")

    return {
        "status": "verified",
        "backup_id": clean_id,
        "rpo_minutes": rpo_minutes,
    }


def evaluate_health_and_monitoring(
    health_check_ok: bool,
    structured_logs_enabled: bool,
    metrics_alerts_enabled: bool,
    error_rate_percent: float = 0.1,
    max_error_rate_percent: float = 1.0,
) -> Dict[str, Any]:
    if isinstance(error_rate_percent, bool) or not isinstance(error_rate_percent, (int, float)) or error_rate_percent < 0:
        raise DeploymentError("error_rate_percent must be a non-negative number")
    if not health_check_ok:
        raise DeploymentError("Service health check failed; deployment unhealthy")
    if not structured_logs_enabled:
        raise DeploymentError("Centralized structured logging must be enabled")
    if not metrics_alerts_enabled:
        raise DeploymentError("Metrics and alerting must be enabled for monitoring")
    if error_rate_percent > max_error_rate_percent:
        raise DeploymentError(
            f"Error rate ({error_rate_percent}%) exceeds threshold ({max_error_rate_percent}%)"
        )

    return {
        "status": "healthy",
        "error_rate_percent": float(error_rate_percent),
        "monitoring_active": True,
    }