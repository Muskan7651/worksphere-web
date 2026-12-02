from typing import Any, Dict, List


class IncidentResponseError(ValueError):
    """Safe architecture and incident response error without leaking internals or secrets."""


INCIDENT_SCENARIOS = [
    "database_latency",
    "redis_outage",
    "duplicate_events",
    "background_job_failure",
    "external_email_failure",
    "stale_task_update",
    "cross_tenant_access",
]


def build_architecture_and_dataflow() -> Dict[str, Any]:
    return {
        "components": [
            "nextjs_client",
            "reverse_proxy_https",
            "node_api_service",
            "fastapi_analytics_service",
            "redis_queue_and_cache",
            "primary_database",
            "notification_worker",
        ],
        "data_flows": [
            "Client -> Reverse Proxy -> Node API / FastAPI -> Primary DB & Redis",
            "Node API -> Redis Queue -> Notification Worker (idempotent event + deduped alerts)",
            "Cross-tenant requests blocked at auth/tenant boundary before DB read/write",
        ],
    }


def handle_concurrent_task_update(
    task_id: str,
    actor_tenant_id: str,
    resource_tenant_id: str,
    actor_user: str,
    expected_version: int,
    current_version: int,
    new_title: str,
    existing_history: List[Dict[str, Any]],
    notification_event_id: str,
    sent_notification_ids: List[str],
) -> Dict[str, Any]:
    tid = (task_id or "").strip()
    actor_tid = (actor_tenant_id or "").strip()
    res_tid = (resource_tenant_id or "").strip()
    user = (actor_user or "").strip()
    title = (new_title or "").strip()
    notif_id = (notification_event_id or "").strip()

    if not tid or not actor_tid or not res_tid or not user or not title or not notif_id:
        raise IncidentResponseError("task_id, tenant IDs, actor_user, new_title, and notification_event_id are required")

    if actor_tid != res_tid:
        raise IncidentResponseError("Cross-tenant access denied: tenant boundary check failed")

    if not isinstance(expected_version, int) or isinstance(expected_version, bool) or expected_version < 1:
        raise IncidentResponseError("expected_version must be a positive integer")
    if not isinstance(current_version, int) or isinstance(current_version, bool) or current_version < 1:
        raise IncidentResponseError("current_version must be a positive integer")

    # Prevent silent overwrite when two users edit concurrently with stale version
    if expected_version != current_version:
        raise IncidentResponseError(
            f"Stale task update conflict: expected version {expected_version}, current version is {current_version}; refresh before saving"
        )

    next_version = current_version + 1
    updated_history = list(existing_history) + [
        {
            "version": next_version,
            "actor": user,
            "title": title,
        }
    ]

    seen_ids = set(sent_notification_ids)
    already_notified = notif_id in seen_ids
    if not already_notified:
        seen_ids.add(notif_id)

    return {
        "status": "updated",
        "task_id": tid,
        "version": next_version,
        "title": title,
        "activity_history": updated_history,
        "notification_sent": not already_notified,
        "duplicate_notification_suppressed": already_notified,
        "recorded_notification_ids": sorted(list(seen_ids)),
    }


def run_incident_drill(
    scenario: str,
    actor_tenant_id: str = "tenant_a",
    resource_tenant_id: str = "tenant_a",
    simulated_failure: bool = True,
) -> Dict[str, Any]:
    key = (scenario or "").strip().lower()
    if key not in INCIDENT_SCENARIOS:
        raise IncidentResponseError(f"Unknown incident scenario: {scenario}")

    if key == "cross_tenant_access" and (actor_tenant_id or "").strip() != (resource_tenant_id or "").strip():
        return {
            "scenario": key,
            "drill_status": "mitigated_and_recovered",
            "blocked": True,
            "root_cause": "Request carried mismatched tenant context against target resource.",
            "recovery_action": "Rejected request with 403 boundary error and logged audit event.",
        }

    if not simulated_failure:
        return {
            "scenario": key,
            "drill_status": "healthy_baseline",
            "root_cause": "No fault injected during baseline check.",
            "recovery_action": "Nominal service operation verified.",
        }

    recovery_map = {
        "database_latency": (
            "Connection pool saturation and slow unindexed query under load.",
            "Enforced query timeout, read-replica routing, and connection pool cap.",
        ),
        "redis_outage": (
            "Redis broker/cache node unreachable during peak traffic.",
            "Activated circuit breaker, DB fallback for non-critical reads, and queue retry.",
        ),
        "duplicate_events": (
            "Upstream webhook/event redelivered same event_id multiple times.",
            "Deduplicated by idempotency key in transactional store before side effects.",
        ),
        "background_job_failure": (
            "Worker crashed mid-job due to transient timeout.",
            "Re-queued job with exponential backoff and moved poison jobs to DLQ.",
        ),
        "external_email_failure": (
            "Third-party SMTP/email provider returned 503 transient errors.",
            "Deferred email delivery with backoff queue without failing core task commit.",
        ),
        "stale_task_update": (
            "Concurrent editor submitted update based on outdated task version.",
            "Rejected stale version write to prevent silent overwrite and preserved audit log.",
        ),
        "cross_tenant_access": (
            "Attempted access to another tenant's workspace resource.",
            "Enforced strict tenant_id scoping and returned safe authorization error.",
        ),
    }

    rca, recovery = recovery_map[key]
    return {
        "scenario": key,
        "drill_status": "mitigated_and_recovered",
        "root_cause": rca,
        "recovery_action": recovery,
        "recovery_evidence_captured": True,
    }