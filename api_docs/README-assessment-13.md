# WorkSphere API Documentation (Assessment 13)

Provides structured OpenAPI/Swagger specifications for both the Node API and FastAPI analytics/queue services, covering Bearer token authentication, HMAC-signed webhooks, request/response payload examples, validation error responses, pagination metadata, rate limit quotas, and `/v1` API versioning.

## Design Decisions

- **Consistent Service Contracts Across Node & FastAPI**: Both service specs share reusable `bearerAuth` and `webhookSignature` security schemes alongside `ValidationErrorResponse`, `PaginationMeta`, and `WebhookEvent` schemas so clients consume predictable contracts across services.
- **Explicit Versioning & Quota Guardrails**: Base server paths expose `/v1` routes with documented rate limit quotas and boundary validators for pagination (`page`, `page_size`) and request quotas.
- **Safe Error Handling**: Validation helpers raise clear `ApiDocError` messages on invalid ranges or exceeded quotas without exposing internal stack traces or secrets.

## Run Tests

From repository root (`worksphere-web`):

```bash
python -m unittest discover -s api_docs -v