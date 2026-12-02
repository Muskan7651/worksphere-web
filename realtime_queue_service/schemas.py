from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field, field_validator


class TaskRealtimeEvent(BaseModel):
    event_id: str = Field(..., min_length=1, max_length=120)
    project_id: str = Field(..., min_length=1, max_length=120)
    task_id: str = Field(..., min_length=1, max_length=120)
    event_type: str = Field(..., min_length=1, max_length=80)
    payload: Dict[str, Any] = Field(default_factory=dict)

    @field_validator("event_type")
    @classmethod
    def normalize_event_type(cls, value: str) -> str:
        cleaned = value.strip().lower()
        allowed = {"task_created", "task_updated", "task_completed", "comment_added"}
        if cleaned not in allowed:
            raise ValueError(f"Unsupported event_type: {value}")
        return cleaned


class BackgroundJobRequest(BaseModel):
    job_id: str = Field(..., min_length=1, max_length=120)
    idempotency_key: str = Field(..., min_length=1, max_length=150)
    job_type: str = Field(..., min_length=1, max_length=80)
    payload: Dict[str, Any] = Field(default_factory=dict)
    max_retries: int = Field(default=3, ge=0, le=10)

    @field_validator("job_type")
    @classmethod
    def normalize_job_type(cls, value: str) -> str:
        cleaned = value.strip().lower()
        allowed = {"notification", "reminder", "analytics_sync"}
        if cleaned not in allowed:
            raise ValueError(f"Unsupported job_type: {value}")
        return cleaned


class DeadLetterItem(BaseModel):
    job_id: str
    idempotency_key: str
    job_type: str
    attempts: int
    last_error: str


class QueueStatusSummary(BaseModel):
    pending_count: int
    completed_count: int
    dead_letter_count: int
    dead_letters: List[DeadLetterItem] = Field(default_factory=list)
    active_subscribers: Dict[str, int] = Field(default_factory=dict)