import unittest
from pydantic import ValidationError

from integrations_service.integrations_engine import (
    IntegrationError,
    compute_webhook_signature,
    dispatch_email_notification,
    process_sandbox_subscription,
    process_webhook_event,
    reset_integration_state,
    upload_object_metadata,
)
from integrations_service.schemas import (
    EmailDispatchRequest,
    ObjectStorageUploadRequest,
    SandboxSubscriptionRequest,
    WebhookEventRequest,
)


class TestIntegrationsService(unittest.TestCase):
    def setUp(self):
        reset_integration_state()

    def test_main_success_path_email_storage_webhook_and_subscription(self):
        email_res = dispatch_email_notification(
            EmailDispatchRequest(
                provider="resend",
                to_email="team@worksphere.dev",
                subject="Task Update",
                body="Sprint board updated.",
            )
        )
        self.assertEqual(email_res["status"], "queued")

        storage_res = upload_object_metadata(
            ObjectStorageUploadRequest(
                provider="s3_compatible",
                bucket="worksphere-artifacts",
                object_key="/exports/report.pdf",
                content_type="application/pdf",
                size_bytes=2048,
            )
        )
        self.assertEqual(storage_res["status"], "stored")
        self.assertEqual(storage_res["object_key"], "exports/report.pdf")

        secret = "worksphere-webhook-secret"
        payload = {"invoice_id": "inv_101", "status": "paid"}
        sig = compute_webhook_signature(secret, "evt_101", payload)
        wh_req = WebhookEventRequest(
            source="billing_sandbox",
            event_id="evt_101",
            event_type="invoice.paid",
            payload=payload,
        )
        wh_res = process_webhook_event(wh_req, webhook_secret=secret, signature=sig)
        self.assertEqual(wh_res["status"], "processed")

        # Duplicate webhook event is safely ignored
        dup_res = process_webhook_event(wh_req, webhook_secret=secret, signature=sig)
        self.assertEqual(dup_res["status"], "duplicate_ignored")

        # Sandbox subscription with idempotency key
        sub_req = SandboxSubscriptionRequest(
            customer_id="cust_42",
            plan_code="pro_monthly",
            amount_cents=2900,
            currency="USD",
            idempotency_key="idem_sub_42",
        )
        first_sub = process_sandbox_subscription(sub_req)
        self.assertEqual(first_sub["status"], "active_sandbox")
        self.assertFalse(first_sub["idempotent_replay"])

        replay_sub = process_sandbox_subscription(sub_req)
        self.assertTrue(replay_sub["idempotent_replay"])

    def test_invalid_inputs_and_bad_signature_raise_errors(self):
        with self.assertRaises(ValidationError):
            EmailDispatchRequest(
                provider="resend",
                to_email="not-an-email",
                subject="",
                body="hello",
            )

        with self.assertRaises(IntegrationError):
            process_webhook_event(
                WebhookEventRequest(
                    source="billing_sandbox",
                    event_id="evt_bad_sig",
                    event_type="invoice.paid",
                    payload={},
                ),
                webhook_secret="worksphere-webhook-secret",
                signature="invalid-signature",
            )

        with self.assertRaises(IntegrationError):
            process_sandbox_subscription(
                SandboxSubscriptionRequest(
                    customer_id="cust_99",
                    plan_code="unknown_plan",
                    amount_cents=1000,
                    currency="USD",
                )
            )


if __name__ == "__main__":
    unittest.main()