import unittest

from testing_strategy.strategy_runner import (
    StrategyError,
    check_permission,
    detect_concurrent_edit,
    evaluate_job_retry,
    evaluate_test_suite,
    verify_tenant_isolation,
)


class TestTestingStrategy(unittest.TestCase):
    def test_main_success_path_all_layers_and_scenarios(self):
        self.assertEqual(verify_tenant_isolation("tenant_a", "tenant_a")["status"], "isolated_ok")
        self.assertEqual(check_permission("admin", "delete_task")["status"], "authorized")
        self.assertEqual(detect_concurrent_edit(3, 3)["next_version"], 4)
        self.assertEqual(evaluate_job_retry(2, max_attempts=3, transient_error=True)["backoff_seconds"], 2)

        suite_res = evaluate_test_suite(
            {
                "frontend_component": {"passed": 8, "failed": 0},
                "node_unit_api": {"passed": 10, "failed": 0},
                "python_unit": {"passed": 14, "failed": 0},
                "db_integration": {"passed": 6, "failed": 0},
                "playwright_e2e": {"passed": 5, "failed": 0},
            }
        )
        self.assertEqual(suite_res["status"], "passed")
        self.assertEqual(suite_res["total_passed"], 43)

    def test_tenant_isolation_permissions_concurrency_retry_and_failure_paths(self):
        # Cross-tenant access blocked
        with self.assertRaises(StrategyError):
            verify_tenant_isolation("tenant_a", "tenant_b")

        # Unauthorized role/action blocked
        with self.assertRaises(StrategyError):
            check_permission("viewer", "delete_task")

        # Stale version concurrent edit blocked
        with self.assertRaises(StrategyError):
            detect_concurrent_edit(expected_version=2, current_version=5)

        # Non-transient failure or exhausted retries blocked
        with self.assertRaises(StrategyError):
            evaluate_job_retry(1, max_attempts=3, transient_error=False)

        with self.assertRaises(StrategyError):
            evaluate_job_retry(4, max_attempts=3, transient_error=True)


if __name__ == "__main__":
    unittest.main()