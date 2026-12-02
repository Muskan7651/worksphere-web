import unittest

from production_deployment.deployment_manager import (
    DeploymentError,
    evaluate_health_and_monitoring,
    validate_database_access,
    validate_domain_and_proxy,
    verify_backup_and_restore,
)


class TestProductionDeployment(unittest.TestCase):
    def test_main_success_path_domain_db_backup_and_monitoring(self):
        proxy_res = validate_domain_and_proxy(
            domain="app.worksphere.example.com",
            https_enabled=True,
            reverse_proxy_enabled=True,
            secret_manager_configured=True,
        )
        self.assertEqual(proxy_res["status"], "ready")

        db_res = validate_database_access(
            private_subnet_only=True,
            tls_required=True,
            least_privilege_user=True,
            public_ip_exposed=False,
        )
        self.assertEqual(db_res["status"], "restricted_ok")

        backup_res = verify_backup_and_restore(
            backup_id="snap-20261203-01",
            automated_schedule=True,
            restore_tested=True,
            rpo_minutes=15,
        )
        self.assertEqual(backup_res["status"], "verified")

        health_res = evaluate_health_and_monitoring(
            health_check_ok=True,
            structured_logs_enabled=True,
            metrics_alerts_enabled=True,
            error_rate_percent=0.2,
        )
        self.assertEqual(health_res["status"], "healthy")

    def test_invalid_inputs_security_boundaries_and_failure_paths(self):
        # Missing HTTPS or invalid domain rejected
        with self.assertRaises(DeploymentError):
            validate_domain_and_proxy(domain="invalid", https_enabled=True)

        with self.assertRaises(DeploymentError):
            validate_domain_and_proxy(domain="app.worksphere.example.com", https_enabled=False)

        # Public DB exposure or unverified restore rejected
        with self.assertRaises(DeploymentError):
            validate_database_access(
                private_subnet_only=True,
                tls_required=True,
                least_privilege_user=True,
                public_ip_exposed=True,
            )

        with self.assertRaises(DeploymentError):
            verify_backup_and_restore(
                backup_id="snap-20261203-01",
                automated_schedule=True,
                restore_tested=False,
            )

        # Unhealthy / high error rate rejected
        with self.assertRaises(DeploymentError):
            evaluate_health_and_monitoring(
                health_check_ok=True,
                structured_logs_enabled=True,
                metrics_alerts_enabled=True,
                error_rate_percent=4.5,
                max_error_rate_percent=1.0,
            )


if __name__ == "__main__":
    unittest.main()