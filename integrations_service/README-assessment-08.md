# WorkSphere Third-Party Integrations Service (Assessment 08)

Implements email notification dispatch, object storage metadata handling, HMAC-verified webhook ingestion with duplicate event deduplication, and idempotent sandbox subscription billing.

## Design Decisions

- **Webhook Signature & Deduplication**: Inbound webhooks require a valid HMAC-SHA256 signature (`hmac.compare_digest`) and deduplicate repeated deliveries by `source:event_id`.
- **Idempotent Sandbox Subscriptions**: Subscription requests carrying an `idempotency_key` return the recorded sandbox outcome safely on retries without duplicate charges.
- **Input & Provider Validation**: Pydantic schemas and explicit provider/plan allowlists reject malformed inputs or unsupported providers cleanly without exposing internal secrets or stack traces.

## Run Tests

From repository root (`worksphere-web`):

```bash
python -m unittest discover -s integrations_service -v