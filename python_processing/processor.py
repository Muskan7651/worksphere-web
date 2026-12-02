import csv
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, Iterator, List, Optional


class ProcessingError(ValueError):
    """Safe domain/validation error without exposing sensitive internals."""


def _parse_iso_date(value: Optional[str]) -> Optional[datetime]:
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(text)
    except ValueError as exc:
        raise ProcessingError(f"Invalid ISO date format: {value}") from exc
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _parse_hours(value: Any) -> float:
    if value is None or str(value).strip() == "":
        return 0.0
    try:
        hours = float(value)
    except (TypeError, ValueError) as exc:
        raise ProcessingError(f"Invalid hours value: {value}") from exc
    if hours < 0 or hours > 10000:
        raise ProcessingError("Hours must be between 0 and 10000")
    return hours


def _normalize_row(raw: Dict[str, Any], row_num: int) -> Dict[str, Any]:
    task_id = str(raw.get("task_id") or raw.get("id") or "").strip()
    if not task_id:
        raise ProcessingError(f"Row {row_num}: missing required task_id")

    assignee = str(raw.get("assignee") or raw.get("owner") or "unassigned").strip() or "unassigned"
    status = str(raw.get("status") or "open").strip().lower()
    if status not in {"open", "in_progress", "completed", "blocked"}:
        raise ProcessingError(f"Row {row_num}: invalid status '{status}'")

    hours_logged = _parse_hours(raw.get("hours_logged", raw.get("hours", 0)))
    due_dt = _parse_iso_date(raw.get("due_date"))

    return {
        "task_id": task_id,
        "assignee": assignee,
        "status": status,
        "hours_logged": hours_logged,
        "due_dt": due_dt,
        "due_date": due_dt.isoformat() if due_dt else None,
    }


def iter_task_rows(input_path: Path) -> Iterator[Dict[str, Any]]:
    """Stream task rows one by one from a CSV file without loading full dataset."""
    path = Path(input_path)
    if not path.exists() or not path.is_file():
        raise ProcessingError("Input file does not exist")

    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames:
            raise ProcessingError("CSV file is missing header row")
        for idx, row in enumerate(reader, start=2):
            yield _normalize_row(row, idx)


def process_task_export(
    input_path: Path,
    reference_time: Optional[datetime] = None,
    strict: bool = False,
) -> Dict[str, Any]:
    """Compute productivity metrics and identify overdue tasks using streaming."""
    now = (
        reference_time.astimezone(timezone.utc)
        if (reference_time and reference_time.tzinfo)
        else (reference_time or datetime.now(timezone.utc)).replace(tzinfo=timezone.utc)
        if reference_time
        else datetime.now(timezone.utc)
    )

    total_tasks = 0
    completed_tasks = 0
    total_hours = 0.0
    skipped_rows = 0
    by_assignee: Dict[str, Dict[str, Any]] = {}
    overdue_tasks: List[Dict[str, Any]] = []

    for item in iter_task_rows(input_path):
        try:
            total_tasks += 1
            total_hours += item["hours_logged"]
            if item["status"] == "completed":
                completed_tasks += 1

            assignee = item["assignee"]
            if assignee not in by_assignee:
                by_assignee[assignee] = {
                    "assignee": assignee,
                    "total_tasks": 0,
                    "completed_tasks": 0,
                    "hours_logged": 0.0,
                }
            by_assignee[assignee]["total_tasks"] += 1
            by_assignee[assignee]["hours_logged"] = round(
                by_assignee[assignee]["hours_logged"] + item["hours_logged"], 2
            )
            if item["status"] == "completed":
                by_assignee[assignee]["completed_tasks"] += 1

            is_overdue = (
                item["due_dt"] is not None
                and item["status"] != "completed"
                and item["due_dt"] < now
            )
            if is_overdue:
                overdue_tasks.append(
                    {
                        "task_id": item["task_id"],
                        "assignee": assignee,
                        "status": item["status"],
                        "due_date": item["due_date"],
                        "hours_logged": round(item["hours_logged"], 2),
                    }
                )
        except ProcessingError:
            if strict:
                raise
            skipped_rows += 1

    completion_rate = round((completed_tasks / total_tasks) * 100, 2) if total_tasks else 0.0
    assignee_metrics: List[Dict[str, Any]] = []
    for stats in sorted(by_assignee.values(), key=lambda x: x["assignee"]):
        t = stats["total_tasks"]
        c = stats["completed_tasks"]
        assignee_metrics.append(
            {
                **stats,
                "completion_rate_pct": round((c / t) * 100, 2) if t else 0.0,
            }
        )

    return {
        "generated_at": now.isoformat(),
        "summary": {
            "total_tasks": total_tasks,
            "completed_tasks": completed_tasks,
            "completion_rate_pct": completion_rate,
            "total_hours_logged": round(total_hours, 2),
            "overdue_count": len(overdue_tasks),
            "skipped_rows": skipped_rows,
        },
        "by_assignee": assignee_metrics,
        "overdue_tasks": overdue_tasks,
    }


def write_csv_report(report: Dict[str, Any], output_csv_path: Path) -> Path:
    """Write overdue/summary report rows incrementally to CSV."""
    out = Path(output_csv_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = ["task_id", "assignee", "status", "due_date", "hours_logged"]
    with out.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in report.get("overdue_tasks", []):
            writer.writerow({k: row.get(k, "") for k in fieldnames})
    return out


def write_json_report(report: Dict[str, Any], output_json_path: Path) -> Path:
    """Write full metrics & overdue report to JSON."""
    out = Path(output_json_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2)
    return out