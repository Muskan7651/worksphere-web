import unittest
from pydantic import ValidationError

from analytics_service.analytics_engine import compute_project_analytics
from analytics_service.app import _verify_service_auth, health, ready
from analytics_service.schemas import ProjectAnalyticsRequest

try:
    from fastapi import HTTPException
    from fastapi.testclient import TestClient
    from analytics_service.app import EXPECTED_SERVICE_KEY, app

    HAS_FASTAPI_CLIENT = True
except Exception:
    HAS_FASTAPI_CLIENT = False
    HTTPException = Exception
    TestClient = None
    app = None
    EXPECTED_SERVICE_KEY = "worksphere-analytics-dev-key"


class TestAnalyticsService(unittest.TestCase):
    def test_main_success_path_analytics_and_endpoint(self):
        payload = ProjectAnalyticsRequest(
            project_id="proj-alpha",
            tasks=[
                {
                    "task_id": "T-1",
                    "assignee": "alice",
                    "status": "completed",
                    "hours_logged": 5.0,
                    "cycle_time_hours": 12.0,
                    "is_overdue": False,
                },
                {
                    "task_id": "T-2",
                    "assignee": "alice",
                    "status": "open",
                    "hours_logged": 3.0,
                    "cycle_time_hours": 24.0,
                    "is_overdue": False,
                },
                {
                    "task_id": "T-3",
                    "assignee": "bob",
                    "status": "completed",
                    "hours_logged": 4.0,
                    "cycle_time_hours": 18.0,
                    "is_overdue": False,
                },
            ],
        )
        result = compute_project_analytics(payload)
        self.assertEqual(result.project_id, "proj-alpha")
        self.assertEqual(result.health_status, "at_risk")
        self.assertEqual(result.completion_rate_pct, 66.67)
        self.assertEqual(result.avg_cycle_time_hours, 18.0)
        self.assertEqual(result.total_hours_logged, 12.0)
        self.assertEqual(result.overdue_count, 0)
        self.assertEqual(len(result.workload_by_assignee), 2)

        if HAS_FASTAPI_CLIENT and app is not None:
            client = TestClient(app)
            health_res = client.get("/health")
            self.assertEqual(health_res.status_code, 200)
            self.assertEqual(health_res.json()["status"], "ok")

            ready_res = client.get("/ready")
            self.assertEqual(ready_res.status_code, 200)

            ok_res = client.post(
                "/api/v1/analytics/project",
                headers={"X-Service-Key": EXPECTED_SERVICE_KEY},
                json=payload.model_dump(),
            )
            self.assertEqual(ok_res.status_code, 200)
            self.assertEqual(ok_res.json()["project_id"], "proj-alpha")

    def test_invalid_input_raises_validation_error(self):
        with self.assertRaises(ValidationError):
            ProjectAnalyticsRequest(
                project_id="",
                tasks=[
                    {
                        "task_id": "T-bad",
                        "assignee": "alice",
                        "status": "invalid_status",
                        "hours_logged": -2.0,
                    }
                ],
            )

    def test_auth_failure_and_boundary_cases(self):
        with self.assertRaises(HTTPException):
            _verify_service_auth(None)

        with self.assertRaises(HTTPException):
            _verify_service_auth("wrong-key")

        self.assertEqual(health()["status"], "ok")
        self.assertEqual(ready()["status"], "ready")


if __name__ == "__main__":
    unittest.main()