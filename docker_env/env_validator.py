from typing import Any, Dict, List


class DockerEnvError(ValueError):
    """Safe configuration error without exposing secrets or stack traces."""


REQUIRED_SERVICES = {
    "frontend",
    "node_api",
    "python_service",
    "postgres",
    "redis",
    "worker",
}

REQUIRED_ENV_KEYS = {
    "POSTGRES_DB",
    "POSTGRES_USER",
    "REDIS_URL",
    "NODE_ENV",
    "ANALYTICS_SERVICE_KEY",
}


def validate_env_template(env_map: Dict[str, str], environment_name: str = "local") -> Dict[str, Any]:
    env_label = environment_name.strip().lower()
    if env_label not in {"local", "staging", "production"}:
        raise DockerEnvError(f"Unsupported environment profile: {environment_name}")

    missing_keys = sorted([k for k in REQUIRED_ENV_KEYS if not (env_map.get(k) or "").strip()])
    if missing_keys:
        raise DockerEnvError(f"Missing required environment keys: {', '.join(missing_keys)}")

    for key, val in env_map.items():
        upper_key = key.upper()
        if any(token in upper_key for token in ("PASSWORD", "SECRET", "PRIVATE_KEY")):
            if (val or "").strip() and len(val.strip()) < 8:
                raise DockerEnvError(f"Secret value too weak for {key}")

    return {
        "status": "valid",
        "environment": env_label,
        "verified_keys": sorted(list(env_map.keys())),
    }


def validate_compose_config(compose_data: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(compose_data, dict):
        raise DockerEnvError("Compose configuration must be a dictionary")

    services = compose_data.get("services")
    if not isinstance(services, dict):
        raise DockerEnvError("Compose configuration missing 'services' mapping")

    present_services = set(services.keys())
    missing_services = sorted(list(REQUIRED_SERVICES - present_services))
    if missing_services:
        raise DockerEnvError(f"Missing required services: {', '.join(missing_services)}")

    volumes = compose_data.get("volumes")
    if not isinstance(volumes, dict) or not volumes:
        raise DockerEnvError("Persistent volumes must be defined for stateful services")

    networks = compose_data.get("networks")
    if not isinstance(networks, dict) or not networks:
        raise DockerEnvError("Internal network must be defined")

    services_without_healthcheck: List[str] = []
    for svc_name, svc_cfg in services.items():
        if not isinstance(svc_cfg, dict) or not svc_cfg.get("healthcheck"):
            services_without_healthcheck.append(svc_name)

    if services_without_healthcheck:
        raise DockerEnvError(
            f"Health checks missing for services: {', '.join(services_without_healthcheck)}"
        )

    return {
        "status": "valid",
        "service_count": len(services),
        "services": sorted(list(services.keys())),
        "volumes": sorted(list(volumes.keys())),
        "networks": sorted(list(networks.keys())),
    }