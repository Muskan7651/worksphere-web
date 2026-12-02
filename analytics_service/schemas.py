from typing import List, Optional
from pydantic import BaseModel, Field, field_validator


class TaskActivityItem(BaseModel):
    task_id: str = Field(..., min_length=1, max_length=100)
    assignee: str = Field(..., min_length=1, max_length=100)
    status: str = Field(..., description="open | in_progress | completed | blocked")
    hours_logged: float = Field(0.0, ge=0.0, le=10000.0)
    cycle_time_hours: Optional[float] = Field(default=None, ge=0.0, le=100000.0)
    is_overdue: bool = False

    @field_validator("status")
    @classmethod
    def validate_status(cls, value: str) -> str:
        allowed = {"open", "in_progress", "completed", "blocked"}
        normalized = value.strip().lower()
        if normalized not in allowed:
            raise ValueError(f"Unsupported task status: {value}")
        return normalized


class ProjectAnalyticsRequest(BaseModel):
    project_id: str = Field(..., min_length=1, max_length=120)
    tasks: List[TaskActivityItem] = Field(..., min_length=1, max_length=5000)


class AssigneeWorkload(BaseModel):
    assignee: str
    total_tasks: int
    completed_tasks: int
    hours_logged: float


class ProjectAnalyticsResponse(BaseModel):
    project_id: str
    health_status: str
    completion_rate_pct: float
    avg_cycle_time_hours: float
    total_hours_logged: float
    overdue_count: int
    delivery_score: float
    workload_by_assignee: List[AssigneeWorkload]