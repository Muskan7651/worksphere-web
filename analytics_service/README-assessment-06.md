# WorkSphere FastAPI Analytics Service (Assessment 06)

Independently deployable FastAPI service computing project health, workload distribution, cycle-time averages, and delivery scores with payload validation, service-key authentication, and health/readiness endpoints.

## Design Decisions

- **Strict Payload Validation**: Pydantic schemas validate task statuses, non-negative hour/cycle-time bounds, and non-empty task lists before analytics computation runs.
- **Service Authentication & Safe Errors**: `POST /api/v1/analytics/project` checks `X-Service-Key` (`ANALYTICS_SERVICE_KEY`) and returns clean error responses without exposing stack traces or secrets.
- **Health & Readiness Probes**: Exposes `GET /health` for liveness and `GET /ready` for configuration readiness.

## Run Tests

From repository root (`worksphere-web`):

```bash
python -m unittest discover -s analytics_service -v