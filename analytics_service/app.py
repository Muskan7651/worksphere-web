import os
from fastapi import FastAPI, Header, HTTPException, Request, status
from fastapi.responses import JSONResponse
from .analytics_engine import compute_project_analytics
from .schemas import ProjectAnalyticsRequest, ProjectAnalyticsResponse

EXPECTED_SERVICE_KEY = os.getenv("ANALYTICS_SERVICE_KEY", "worksphere-analytics-dev-key")

app = FastAPI(
    title="WorkSphere Analytics Service",
    version="1.0.0",
    description="Project health, workload, cycle-time, and delivery analytics API.",
)


@app.exception_handler(Exception)
async def safe_unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Internal analytics processing error"},
    )


def _verify_service_auth(x_service_key: str | None) -> None:
    if not x_service_key or x_service_key != EXPECTED_SERVICE_KEY:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing service key",
        )


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "service": "worksphere-analytics"}


@app.get("/ready")
def ready() -> dict:
    key_configured = bool(EXPECTED_SERVICE_KEY and EXPECTED_SERVICE_KEY.strip())
    if not key_configured:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Service configuration not ready",
        )
    return {"status": "ready", "service": "worksphere-analytics"}


@app.post("/api/v1/analytics/project", response_model=ProjectAnalyticsResponse)
def analyze_project(
    payload: ProjectAnalyticsRequest,
    x_service_key: str | None = Header(default=None, alias="X-Service-Key"),
) -> ProjectAnalyticsResponse:
    _verify_service_auth(x_service_key)
    return compute_project_analytics(payload)