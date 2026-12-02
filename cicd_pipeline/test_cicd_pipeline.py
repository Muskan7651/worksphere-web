from pathlib import Path
import unittest

from cicd_pipeline.pipeline_engine import (
    PipelineError,
    REQUIRED_PIPELINE_STAGES,
    evaluate_deployment_gate,
    plan_rollback,
    validate_pipeline_stages,
)


class TestCICDpipeline(unittest.TestCase):
    def test_main_success_path_stages_gates_rollback_and_workflow_file(self):
        stages_res = validate_pipeline_stages(REQUIRED_PIPELINE_STAGES)
        self.assertEqual(stages_res["status"], "valid")
        self.assertEqual(stages_res["stage_count"], 7)

        staging_gate = evaluate_deployment_gate(
            target_environment="staging",
            passed_checks=["lint", "typecheck", "tests", "security_scan", "image_built"],
        )
        self.assertEqual(staging_gate["status"], "approved_for_deploy")

        prod_gate = evaluate_deployment_gate(
            target_environment="production",
            passed_checks=[
                "lint",
                "typecheck",
                "tests",
                "security_scan",
                "image_built",
                "staging_verified",
            ],
            manual_approval_granted=True,
        )
        self.assertEqual(prod_gate["status"], "approved_for_deploy")

        rollback_res = plan_rollback(
            current_release="v1.4.0",
            target_release="v1.3.2",
            reason="Elevated error rate after release",
        )
        self.assertEqual(rollback_res["status"], "rollback_ready")

        workflow_path = Path(__file__).resolve().parent.parent / ".github" / "workflows" / "cicd.yml"
        self.assertTrue(workflow_path.exists(), ".github/workflows/cicd.yml must exist")
        wf_text = workflow_path.read_text(encoding="utf-8")
        self.assertIn("lint-and-typecheck", wf_text)
        self.assertIn("test-and-security-scan", wf_text)
        self.assertIn("docker-build-and-publish", wf_text)
        self.assertIn("deploy-staging", wf_text)
        self.assertIn("deploy-production-gated", wf_text)

    def test_blocked_gates_missing_stages_and_invalid_rollback_raise_errors(self):
        with self.assertRaises(PipelineError):
            validate_pipeline_stages(["lint_and_typecheck"])

        # Production blocked without manual approval
        with self.assertRaises(PipelineError):
            evaluate_deployment_gate(
                target_environment="production",
                passed_checks=[
                    "lint",
                    "typecheck",
                    "tests",
                    "security_scan",
                    "image_built",
                    "staging_verified",
                ],
                manual_approval_granted=False,
            )

        # Same release rollback rejected
        with self.assertRaises(PipelineError):
            plan_rollback(
                current_release="v1.4.0",
                target_release="v1.4.0",
                reason="Invalid identical version",
            )


if __name__ == "__main__":
    unittest.main()