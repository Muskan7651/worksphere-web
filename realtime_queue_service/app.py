from typing import Any, Dict, Optional
from .queue_engine import JobQueueBroker, JobQueueError, RealtimeUpdateHub
from .schemas import BackgroundJobRequest, QueueStatusSummary, TaskRealtimeEvent

try:
    from fastapi import FastAPI, HTTPException, status

    HAS_FASTAPI = True
except Exception:
    HAS_FASTAPI = False
    FastAPI = None  # type: ignore[assignment]
    HTTPException = None  # type: ignore[assignment]
    status = None  # type: ignore[assignment]


hub = RealtimeUpdateHub()
broker = JobQueueBroker(hub=hub)


def _default_job_handler(job_ctx: Dict[str, Any]) -> None:
    if job_ctx.get("payload", {}).get("force_fail"):
        raise RuntimeError("Simulated transient job failure")


def publish_update_event(raw_event: Dict[str, Any]) -> Dict[str, Any]:
    event = TaskRealtimeEvent(**raw_event)
    return hub.publish_task_update(event)


def enqueue_background_job(raw_job: Dict[str, Any]) -> Dict[str, Any]:
    job = BackgroundJobRequest(**raw_job)
    return broker.enqueue(job)


def run_worker_tick(simulate_crash_before_ack: bool = False) -> Optional[Dict[str, Any]]:
    return broker.run_next(
        handler=_default_job_handler,
        simulate_crash_before_ack=simulate_crash_before_ack,
    )


def recover_worker_state() -> int:
    return broker.recover_after_restart()


def get_queue_summary() -> QueueStatusSummary:
    return broker.summary()


if HAS_FASTAPI and FastAPI is not None:
    app = FastAPI(
        title="WorkSphere Real-Time Updates & Job Queue Service",
        version="1.0.0",
    )

    @app.post("/api/v1/realtime/events")
    def api_publish_event(event: TaskRealtimeEvent) -> Dict[str, Any]:
        try:
            return hub.publish_task_update(event)
        except JobQueueError as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    @app.post("/api/v1/jobs/enqueue")
    def api_enqueue_job(job: BackgroundJobRequest) -> Dict[str, Any]:
        return broker.enqueue(job)

    @app.post("/api/v1/jobs/worker/tick")
    def api_worker_tick(simulate_crash_before_ack: bool = False) -> Dict[str, Any]:
        res = run_worker_tick(simulate_crash_before_ack=simulate_crash_before_ack)
        return {"result": res, "summary": broker.summary().model_dump()}

    @app.post("/api/v1/jobs/worker/recover")
    def api_worker_recover() -> Dict[str, Any]:
        recovered = broker.recover_after_restart()
        return {"recovered_jobs": recovered, "summary": broker.summary().model_dump()}

    @app.get("/api/v1/jobs/status")
    def api_queue_status() -> Dict[str, Any]:
        return broker.summary().model_dump()
else:
    app = None