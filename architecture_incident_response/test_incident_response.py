import unittest

from architecture_incident_response.incident_responder import (
    INCIDENT_SCENARIOS,
    IncidentResponseError,
    build_architecture_and_dataflow,
    handle_concurrent_task_update,
    run_incident_drill,
)


class TestArchitectureAndIncidentResponse(unittest.TestCase):
    def test_main_success_path_concurrent_edits_history_dedup_and_drills(self):
        arch = build_architecture_and_dataflow()
        self.assertIn("primary_database", arch["components"])
        self.assertIn("redis_queue_and_cache", arch["components"])

        # First edit succeeds and records history + sends notification once
        first_edit = handle_concurrent_task_update(
            task_id="tsk_501",
            actor_tenant_id="tenant_a",
            resource_tenant_id="tenant_a",
            actor_user="alice",
            expected_version=1,
            current_version=1,
            new_title="Finalize release checklist",
            existing_history=[{"version": 1, "actor": "system", "title": "Draft checklist"}],
            notification_event_id="notif_001",
            sent_notification_ids=[],
        )
        self.assertEqual(first_edit["version"], 2)
        self.assertEqual(len(first_edit["activity_history"]), 2)
        self.assertTrue(first_edit["notification_sent"])
        self.assertFalse(first_edit["duplicate_notification_suppressed"])

        # Retry with same notification_event_id suppresses duplicate notification
        retry_edit = handle_concurrent_task_update(
            task_id="tsk_501",
            actor_tenant_id="tenant_a",
            resource_tenant_id="tenant_a",
            actor_user="alice",
            expected_version=2,
            current_version=2,
            new_title="Finalize release checklist v2",
            existing_history=first_edit["activity_history"],
            notification_event_id="notif_001",
            sent_notification_ids=first_edit["recorded_notification_ids"],
        )
        self.assertEqual(retry_edit["version"], 3)
        self.assertTrue(retry_edit["duplicate_notification_suppressed"])
        self.assertFalse(retry_edit["notification_sent"])

        for scenario in INCIDENT_SCENARIOS:
            drill = run_incident_drill(scenario=scenario, simulated_failure=True)
            self.assertEqual(drill["drill_status"], "mitigated_and_recovered")

    def test_stale_update_cross_tenant_and_invalid_inputs_raise_errors(self):
        # Second user with stale version cannot silently overwrite
        with self.assertRaises(IncidentResponseError):
            handle_concurrent_task_update(
                task_id="tsk_501",
                actor_tenant_id="tenant_a",
                resource_tenant_id="tenant_a",
                actor_user="bob",
                expected_version=1,
                current_version=2,
                new_title="Bob stale overwrite",
                existing_history=[],
                notification_event_id="notif_002",
                sent_notification_ids=[],
            )

        # Cross-tenant update blocked
        with self.assertRaises(IncidentResponseError):
            handle_concurrent_task_update(
                task_id="tsk_501",
                actor_tenant_id="tenant_a",
                resource_tenant_id="tenant_b",
                actor_user="alice",
                expected_version=2,
                current_version=2,
                new_title="Cross tenant attempt",
                existing_history=[],
                notification_event_id="notif_003",
                sent_notification_ids=[],
            )

        with self.assertRaises(IncidentResponseError):
            run_incident_drill(scenario="unknown_fault")


if __name__ == "__main__":
    unittest.main()