from pathlib import Path
import unittest

from docker_env.env_validator import (
    DockerEnvError,
    REQUIRED_SERVICES,
    validate_compose_config,
    validate_env_template,
)


def _load_env_file(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        values[k.strip()] = v.strip()
    return values


class TestDockerEnv(unittest.TestCase):
    def setUp(self):
        self.base_dir = Path(__file__).resolve().parent

    def test_main_success_path_dockerfiles_and_env_template(self):
        env_path = self.base_dir / ".env.example"
        self.assertTrue(env_path.exists(), ".env.example must exist")
        env_map = _load_env_file(env_path)

        res = validate_env_template(env_map, environment_name="staging")
        self.assertEqual(res["status"], "valid")
        self.assertEqual(res["environment"], "staging")

        # Verify all Dockerfiles use multi-stage builds and non-root users
        for df_name in ("Dockerfile.python", "Dockerfile.node", "Dockerfile.frontend"):
            df_text = (self.base_dir / df_name).read_text(encoding="utf-8")
            self.assertIn("AS builder", df_text)
            self.assertIn("AS runtime", df_text)
            self.assertIn("USER appuser", df_text)

        # Verify docker-compose.yml declares all 6 services, volumes, network, and healthchecks
        compose_text = (self.base_dir / "docker-compose.yml").read_text(encoding="utf-8")
        for svc in REQUIRED_SERVICES:
            self.assertIn(f"{svc}:", compose_text)
        self.assertIn("worksphere_internal:", compose_text)
        self.assertIn("pgdata:", compose_text)
        self.assertIn("redisdata:", compose_text)
        self.assertGreaterEqual(compose_text.count("healthcheck:"), len(REQUIRED_SERVICES))

        compose_summary = validate_compose_config(
            {
                "services": {
                    svc: {"healthcheck": {"test": ["CMD", "true"]}} for svc in REQUIRED_SERVICES
                },
                "volumes": {"pgdata": {}, "redisdata": {}},
                "networks": {"worksphere_internal": {"driver": "bridge"}},
            }
        )
        self.assertEqual(compose_summary["status"], "valid")
        self.assertEqual(compose_summary["service_count"], 6)

    def test_invalid_env_and_compose_configurations_raise_safe_errors(self):
        with self.assertRaises(DockerEnvError):
            validate_env_template({"POSTGRES_DB": "worksphere"}, environment_name="production")

        with self.assertRaises(DockerEnvError):
            validate_env_template(
                {
                    "POSTGRES_DB": "worksphere",
                    "POSTGRES_USER": "user",
                    "POSTGRES_PASSWORD": "123",
                    "REDIS_URL": "redis://redis:6379/0",
                    "NODE_ENV": "production",
                    "ANALYTICS_SERVICE_KEY": "valid-key-123",
                },
                environment_name="production",
            )

        with self.assertRaises(DockerEnvError):
            validate_compose_config(
                {
                    "services": {"frontend": {}},
                    "volumes": {},
                    "networks": {},
                }
            )


if __name__ == "__main__":
    unittest.main()