from typing import Dict, List
from .schemas import AssigneeWorkload, ProjectAnalyticsRequest, ProjectAnalyticsResponse


def compute_project_analytics(payload: ProjectAnalyticsRequest) -> ProjectAnalyticsResponse:
    total_tasks = len(payload.tasks)
    completed_tasks = sum(1 for t in payload.tasks if t.status == "completed")
    blocked_tasks = sum(1 for t in payload.tasks if t.status == "blocked")
    overdue_count = sum(1 for t in payload.tasks if t.is_overdue and t.status != "completed")
    total_hours = round(sum(t.hours_logged for t in payload.tasks), 2)

    cycle_times = [t.cycle_time_hours for t in payload.tasks if t.cycle_time_hours is not None]
    avg_cycle_time = round(sum(cycle_times) / len(cycle_times), 2) if cycle_times else 0.0

    completion_rate = round((completed_tasks / total_tasks) * 100, 2) if total_tasks else 0.0
    overdue_penalty = min(40.0, (overdue_count / total_tasks) * 50.0) if total_tasks else 0.0
    blocked_penalty = min(20.0, (blocked_tasks / total_tasks) * 25.0) if total_tasks else 0.0
    delivery_score = round(max(0.0, min(100.0, completion_rate - overdue_penalty - blocked_penalty)), 2)

    if delivery_score >= 75.0 and overdue_count == 0:
        health_status = "healthy"
    elif delivery_score >= 45.0:
        health_status = "at_risk"
    else:
        health_status = "critical"

    grouped: Dict[str, Dict[str, object]] = {}
    for task in payload.tasks:
        key = task.assignee.strip()
        if key not in grouped:
            grouped[key] = {
                "assignee": key,
                "total_tasks": 0,
                "completed_tasks": 0,
                "hours_logged": 0.0,
            }
        grouped[key]["total_tasks"] = int(grouped[key]["total_tasks"]) + 1
        grouped[key]["hours_logged"] = round(float(grouped[key]["hours_logged"]) + task.hours_logged, 2)
        if task.status == "completed":
            grouped[key]["completed_tasks"] = int(grouped[key]["completed_tasks"]) + 1

    workload = [
        AssigneeWorkload(
            assignee=str(v["assignee"]),
            total_tasks=int(v["total_tasks"]),
            completed_tasks=int(v["completed_tasks"]),
            hours_logged=float(v["hours_logged"]),
        )
        for v in sorted(grouped.values(), key=lambda item: str(item["assignee"]))
    ]

    return ProjectAnalyticsResponse(
        project_id=payload.project_id,
        health_status=health_status,
        completion_rate_pct=completion_rate,
        avg_cycle_time_hours=avg_cycle_time,
        total_hours_logged=total_hours,
        overdue_count=overdue_count,
        delivery_score=delivery_score,
        workload_by_assignee=workload,
    )