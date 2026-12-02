import unittest
from pydantic import ValidationError

from realtime_queue_service.queue_engine import JobQueueBroker, RealtimeUpdateHub
from realtime_queue_service.schemas import BackgroundJobRequest, TaskRealtimeEvent


class TestRealtimeQueueService(unittest.TestCase):
    def test_main_success_path_realtime_and_job_queue(self):
        hub = RealtimeUpdateHub()
        hub.subscribe("proj-1", "client-a")
        hub.subscribe("proj-1", "client-b")

        event = TaskRealtimeEvent(
            event_id="evt-1",
            project_id="proj-1",
            task_id="task-10",
            event_type="task_updated",
            payload={"status": "in_progress"},
        )
        broadcast = hub.publish_task_update(event)
        self.assertEqual(broadcast["status"], "broadcasted")
        self.assertEqual(broadcast["delivered_to"], ["client-a", "client-b"])

        # Duplicate event is safely ignored
        dup = hub.publish_task_update(event)
        self.assertEqual(dup["status"], "duplicate_ignored")

        broker = JobQueueBroker(hub=hub)
        job = BackgroundJobRequest(
            job_id="job-1",
            idempotency_key="idem-job-1",
            job_type="notification",
            payload={"user": "alice"},
            max_retries=2,
        )
        enq = broker.enqueue(job)
        self.assertEqual(enq["status"], "queued")

        # Duplicate enqueue with same idempotency_key does not re-queue
        dup_enq = broker.enqueue(job)
        self.assertEqual(dup_enq["status"], "idempotent_queued")

        processed = []
        res = broker.run_next(handler=lambda ctx: processed.append(ctx["job_id"]))
        self.assertEqual(res["status"], "completed")
        self.assertEqual(processed, ["job-1"])

        # Re-enqueuing an already completed idempotency_key is ignored
        after_done = broker.enqueue(job)
        self.assertEqual(after_done["status"], "idempotent_completed")

    def test_retries_dead_letter_and_worker_restart_recovery(self):
        broker = JobQueueBroker()

        # 1) Simulate worker crash before ack, then recover after restart
        broker.enqueue(
            BackgroundJobRequest(
                job_id="job-crash",
                idempotency_key="idem-crash",
                job_type="analytics_sync",
                payload={},
                max_retries=1,
            )
        )
        interrupted = broker.run_next(handler=lambda ctx: None, simulate_crash_before_ack=True)
        self.assertEqual(interrupted["status"], "worker_interrupted")

        recovered_count = broker.recover_after_restart()
        self.assertEqual(recovered_count, 1)

        recovered_run = broker.run_next(handler=lambda ctx: None)
        self.assertEqual(recovered_run["status"], "completed")

        # 2) Failing job retries up to max_retries and moves to dead-letter queue
        broker.enqueue(
            BackgroundJobRequest(
                job_id="job-fail",
                idempotency_key="idem-fail",
                job_type="reminder",
                payload={},
                max_retries=1,
            )
        )
        first_try = broker.run_next(handler=lambda ctx: (_ for _ in ()).throw(RuntimeError("boom")))
        self.assertEqual(first_try["status"], "retrying")

        second_try = broker.run_next(handler=lambda ctx: (_ for _ in ()).throw(RuntimeError("boom")))
        self.assertEqual(second_try["status"], "dead_lettered")
        self.assertEqual(broker.summary().dead_letter_count, 1)

    def test_invalid_inputs_raise_validation_error(self):
        with self.assertRaises(ValidationError):
            TaskRealtimeEvent(
                event_id="",
                project_id="proj-1",
                task_id="task-1",
                event_type="unknown_event",
            )

        with self.assertRaises(ValidationError):
            BackgroundJobRequest(
                job_id="job-bad",
                idempotency_key="idem-bad",
                job_type="unsupported_type",
                max_retries=-1,
            )


if __name__ == "__main__":
    unittest.main()