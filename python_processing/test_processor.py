import csv
import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from python_processing.processor import (
    ProcessingError,
    iter_task_rows,
    process_task_export,
    write_csv_report,
    write_json_report,
)


class TestTaskProcessor(unittest.TestCase):
    def test_main_success_path_metrics_overdue_and_reports(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            csv_file = tmp / "tasks.csv"
            with csv_file.open("w", encoding="utf-8", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(["task_id", "assignee", "status", "due_date", "hours_logged"])
                writer.writerow(["T1", "alice", "completed", "2026-11-20T00:00:00Z", "4.5"])
                writer.writerow(["T2", "alice", "open", "2026-11-25T00:00:00Z", "3.0"])
                writer.writerow(["T3", "bob", "in_progress", "2026-12-10T00:00:00Z", "2.5"])
                writer.writerow(["T4", "bob", "completed", "", "1.0"])

            ref_now = datetime(2026, 12, 1, 0, 0, 0, tzinfo=timezone.utc)
            report = process_task_export(csv_file, reference_time=ref_now, strict=True)

            self.assertEqual(report["summary"]["total_tasks"], 4)
            self.assertEqual(report["summary"]["completed_tasks"], 2)
            self.assertEqual(report["summary"]["completion_rate_pct"], 50.0)
            self.assertEqual(report["summary"]["total_hours_logged"], 11.0)
            self.assertEqual(report["summary"]["overdue_count"], 1)
            self.assertEqual(report["overdue_tasks"][0]["task_id"], "T2")

            json_out = write_json_report(report, tmp / "out" / "report.json")
            csv_out = write_csv_report(report, tmp / "out" / "overdue.csv")
            self.assertTrue(json_out.exists())
            self.assertTrue(csv_out.exists())

            loaded = json.loads(json_out.read_text(encoding="utf-8"))
            self.assertEqual(loaded["summary"]["overdue_count"], 1)

    def test_invalid_input_and_strict_failure_path(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            bad_csv = Path(tmpdir) / "bad.csv"
            bad_csv.write_text(
                "task_id,assignee,status,due_date,hours_logged\n,alice,open,,2.0\n",
                encoding="utf-8",
            )
            with self.assertRaises(ProcessingError):
                list(iter_task_rows(bad_csv))

            with self.assertRaises(ProcessingError):
                process_task_export(bad_csv, strict=True)

    def test_boundary_cases_missing_file_and_zero_hours(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            missing = Path(tmpdir) / "does_not_exist.csv"
            with self.assertRaises(ProcessingError):
                process_task_export(missing)

            zero_csv = Path(tmpdir) / "zero.csv"
            zero_csv.write_text(
                "task_id,assignee,status,due_date,hours_logged\nT10,carol,open,,0\n",
                encoding="utf-8",
            )
            report = process_task_export(zero_csv)
            self.assertEqual(report["summary"]["total_tasks"], 1)
            self.assertEqual(report["summary"]["total_hours_logged"], 0.0)
            self.assertEqual(report["summary"]["overdue_count"], 0)


if __name__ == "__main__":
    unittest.main()