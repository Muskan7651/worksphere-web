import hashlib
import hmac
import json
from datetime import datetime, timezone
from typing import Any, Dict, Optional, Set
from .schemas import (
    EmailDispatchRequest,
    ObjectStorageUploadRequest,
    SandboxSubscriptionRequest,
    WebhookEventRequest,
)


class IntegrationError(ValueError):
    """Safe integration error without leaking secrets or stack traces."""


ALLOWED_EMAIL_PROVIDERS = {"resend", "sendgrid", "ses_mock"}
ALLOWED_STORAGE_PROVIDERS = {"s3_compatible", "gcs_mock"}
ALLOWED_PLANS = {"starter_monthly", "pro_monthly", "team_annual"}

_PROCESSED_WEBHOOK_IDS: Set[str] = set()
_PROCESSED_SUBSCRIPTIONS: Dict[str, Dict[str, Any]] = {}


def reset_integration_state() -> None:
    _PROCESSED_WEBHOOK_IDS.clear()
    _PROCESSED_SUBSCRIPTIONS.clear()


def compute_webhook_signature(secret: str, event_id: str, payload: Dict[str, Any]) -> str:
    canonical_body = json.dumps(
        {"event_id": event_id.strip(), "payload": payload},
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    return hmac.new(secret.encode("utf-8"), canonical_body, hashlib.sha256).hexdigest()


def verify_webhook_signature(
    secret: str,
    event_id: str,
    payload: Dict[str, Any],
    provided_signature: Optional[str],
) -> bool:
    if not provided_signature or not provided_signature.strip():
        return False
    expected = compute_webhook_signature(secret, event_id, payload)
    return hmac.compare_digest(expected, provided_signature.strip())


def dispatch_email_notification(req: EmailDispatchRequest) -> Dict[str, Any]:
    provider = req.provider.strip().lower()
    if provider not in ALLOWED_EMAIL_PROVIDERS:
        raise IntegrationError(f"Unsupported email provider: {req.provider}")

    return {
        "status": "queued",
        "provider": provider,
        "recipient": req.to_email,
        "subject": req.subject,
        "sent_at": datetime.now(timezone.utc).isoformat(),
    }


def upload_object_metadata(req: ObjectStorageUploadRequest) -> Dict[str, Any]:
    provider = req.provider.strip().lower()
    if provider not in ALLOWED_STORAGE_PROVIDERS:
        raise IntegrationError(f"Unsupported storage provider: {req.provider}")

    safe_key = req.object_key.lstrip("/")
    return {
        "status": "stored",
        "provider": provider,
        "bucket": req.bucket.strip(),
        "object_key": safe_key,
        "content_type": req.content_type.strip(),
        "size_bytes": req.size_bytes,
    }


def process_webhook_event(
    req: WebhookEventRequest,
    webhook_secret: str = "worksphere-webhook-secret",
    signature: Optional[str] = None,
) -> Dict[str, Any]:
    if not verify_webhook_signature(webhook_secret, req.event_id, req.payload, signature):
        raise IntegrationError("Invalid or missing webhook signature")

    dedupe_key = f"{req.source.strip().lower()}:{req.event_id.strip()}"
    if dedupe_key in _PROCESSED_WEBHOOK_IDS:
        return {
            "status": "duplicate_ignored",
            "event_id": req.event_id.strip(),
            "source": req.source.strip().lower(),
        }

    _PROCESSED_WEBHOOK_IDS.add(dedupe_key)
    return {
        "status": "processed",
        "event_id": req.event_id.strip(),
        "source": req.source.strip().lower(),
        "event_type": req.event_type.strip(),
        "payload_keys": sorted(list(req.payload.keys())),
    }


def process_sandbox_subscription(req: SandboxSubscriptionRequest) -> Dict[str, Any]:
    plan = req.plan_code.strip().lower()
    if plan not in ALLOWED_PLANS:
        raise IntegrationError(f"Invalid subscription plan: {req.plan_code}")

    idem_key = req.idempotency_key.strip() if req.idempotency_key else None
    if idem_key and idem_key in _PROCESSED_SUBSCRIPTIONS:
        cached = dict(_PROCESSED_SUBSCRIPTIONS[idem_key])
        cached["idempotent_replay"] = True
        return cached

    record: Dict[str, Any] = {
        "status": "active_sandbox",
        "provider": req.provider.strip().lower(),
        "customer_id": req.customer_id.strip(),
        "plan_code": plan,
        "amount_cents": req.amount_cents,
        "currency": req.currency,
        "idempotent_replay": False,
    }
    if idem_key:
        _PROCESSED_SUBSCRIPTIONS[idem_key] = dict(record)
    return record