from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional, Set
from .schemas import BackgroundJobRequest, QueueStatusSummary, TaskRealtimeEvent


class JobQueueError(ValueError):
    """Safe error for invalid queue operations without exposing internals."""


@dataclass
class _QueuedJob:
    job_id: str
    idempotency_key: str
    job_type: str
    payload: Dict[str, Any]
    max_retries: int
    attempts: int = 0
    enqueued_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    last_error: Optional[str] = None


@dataclass
class DeadLetterJob:
    job_id: str
    idempotency_key: str
    job_type: str
    attempts: int
    last_error: str
    moved_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class RealtimeUpdateHub:
    """In-memory project subscriber hub for real-time task/project updates."""

    def __init__(self) -> None:
        self._subscribers: Dict[str, Set[str]] = {}
        self._seen_events: Set[str] = set()
        self._delivered_log: List[Dict[str, Any]] = []

    def subscribe(self, project_id: str, client_id: str) -> None:
        proj = project_id.strip()
        client = client_id.strip()
        if not proj or not client:
            raise JobQueueError("project_id and client_id are required")
        self._subscribers.setdefault(proj, set()).add(client)

    def unsubscribe(self, project_id: str, client_id: str) -> None:
        proj = project_id.strip()
        client = client_id.strip()
        if proj in self._subscribers:
            self._subscribers[proj].discard(client)
            if not self._subscribers[proj]:
                del self._subscribers[proj]

    def publish_task_update(self, event: TaskRealtimeEvent) -> Dict[str, Any]:
        dedupe_key = f"{event.project_id.strip()}:{event.event_id.strip()}"
        if dedupe_key in self._seen_events:
            return {
                "status": "duplicate_ignored",
                "event_id": event.event_id.strip(),
                "delivered_to": [],
            }

        self._seen_events.add(dedupe_key)
        recipients = sorted(self._subscribers.get(event.project_id.strip(), set()))
        record = {
            "status": "broadcasted",
            "event_id": event.event_id.strip(),
            "project_id": event.project_id.strip(),
            "task_id": event.task_id.strip(),
            "event_type": event.event_type,
            "delivered_to": recipients,
        }
        self._delivered_log.append(record)
        return record

    def subscriber_counts(self) -> Dict[str, int]:
        return {proj: len(clients) for proj, clients in sorted(self._subscribers.items())}


class JobQueueBroker:
    """Background job queue with idempotency, retries, dead-letter handling, and restart recovery."""

    def __init__(self, hub: Optional[RealtimeUpdateHub] = None) -> None:
        self.hub = hub or RealtimeUpdateHub()
        self._pending: List[_QueuedJob] = []
        self._in_flight: Optional[_QueuedJob] = None
        self._completed_by_idempotency: Dict[str, Dict[str, Any]] = {}
        self._dead_letters: List[DeadLetterJob] = []

    def enqueue(self, job: BackgroundJobRequest) -> Dict[str, Any]:
        idem_key = job.idempotency_key.strip()
        if idem_key in self._completed_by_idempotency:
            return {
                "status": "idempotent_completed",
                "job_id": job.job_id.strip(),
                "idempotency_key": idem_key,
            }

        for existing in self._pending:
            if existing.idempotency_key == idem_key:
                return {
                    "status": "idempotent_queued",
                    "job_id": existing.job_id,
                    "idempotency_key": idem_key,
                }

        queued = _QueuedJob(
            job_id=job.job_id.strip(),
            idempotency_key=idem_key,
            job_type=job.job_type,
            payload=dict(job.payload),
            max_retries=job.max_retries,
        )
        self._pending.append(queued)
        return {
            "status": "queued",
            "job_id": queued.job_id,
            "idempotency_key": idem_key,
        }

    def recover_after_restart(self) -> int:
        """Re-queue any job that was in-flight when a worker restarted."""
        if self._in_flight is None:
            return 0
        recovered = self._in_flight
        self._in_flight = None
        self._pending.insert(0, recovered)
        return 1

    def run_next(
        self,
        handler: Callable[[Dict[str, Any]], None],
        simulate_crash_before_ack: bool = False,
    ) -> Optional[Dict[str, Any]]:
        if not self._pending:
            return None

        job = self._pending.pop(0)
        self._in_flight = job

        if simulate_crash_before_ack:
            return {
                "status": "worker_interrupted",
                "job_id": job.job_id,
                "attempts": job.attempts,
            }

        job.attempts += 1
        try:
            handler(
                {
                    "job_id": job.job_id,
                    "job_type": job.job_type,
                    "payload": job.payload,
                    "attempt": job.attempts,
                }
            )
        except Exception as exc:
            job.last_error = str(exc) or "Job execution failed"
            self._in_flight = None
            if job.attempts <= job.max_retries:
                self._pending.append(job)
                return {
                    "status": "retrying",
                    "job_id": job.job_id,
                    "attempts": job.attempts,
                    "max_retries": job.max_retries,
                }

            dlq_item = DeadLetterJob(
                job_id=job.job_id,
                idempotency_key=job.idempotency_key,
                job_type=job.job_type,
                attempts=job.attempts,
                last_error=job.last_error,
            )
            self._dead_letters.append(dlq_item)
            return {
                "status": "dead_lettered",
                "job_id": job.job_id,
                "attempts": job.attempts,
                "error": job.last_error,
            }

        self._in_flight = None
        result = {
            "status": "completed",
            "job_id": job.job_id,
            "job_type": job.job_type,
            "attempts": job.attempts,
        }
        self._completed_by_idempotency[job.idempotency_key] = result
        return result

    def replay_dead_letter(self, job_id: str) -> bool:
        for idx, dlq in enumerate(self._dead_letters):
            if dlq.job_id == job_id.strip():
                removed = self._dead_letters.pop(idx)
                self._pending.append(
                    _QueuedJob(
                        job_id=removed.job_id,
                        idempotency_key=removed.idempotency_key,
                        job_type=removed.job_type,
                        payload={},
                        max_retries=2,
                        attempts=0,
                    )
                )
                return True
        return False

    def summary(self) -> QueueStatusSummary:
        return QueueStatusSummary(
            pending_count=len(self._pending) + (1 if self._in_flight else 0),
            completed_count=len(self._completed_by_idempotency),
            dead_letter_count=len(self._dead_letters),
            dead_letters=[
                {
                    "job_id": d.job_id,
                    "idempotency_key": d.idempotency_key,
                    "job_type": d.job_type,
                    "attempts": d.attempts,
                    "last_error": d.last_error,
                }
                for d in self._dead_letters
            ],
            active_subscribers=self.hub.subscriber_counts(),
        )