# WorkSphere Docker & Environments (Assessment 09)

Containerizes the WorkSphere stack (`frontend`, `node_api`, `python_service`, `postgres`, `redis`, and `worker`) with multi-stage Docker builds, non-root runtime users, health checks, persistent volumes, an isolated internal network, and environment templates without committing secrets.

## Design Decisions

- **Multi-Stage & Non-Root Images**: `Dockerfile.python`, `Dockerfile.node`, and `Dockerfile.frontend` separate build stages from minimal runtime images and execute under a dedicated non-root `appuser` (`UID 10001`).
- **Health Checks & Startup Ordering**: Every service defines a `healthcheck`, and dependent services (`node_api`, `python_service`, `worker`, `frontend`) wait for `postgres` and `redis` to report healthy.
- **Persistent Volumes & Internal Network**: Stateful data is stored in named volumes (`pgdata`, `redisdata`), while inter-service traffic is isolated on `worksphere_internal`.
- **Environment Reproducibility**: `.env.example` documents required keys across `local`, `staging`, and `production` profiles without storing real credentials.

## Usage & Verification

Copy `.env.example` to `.env`, set environment values, and validate or run from repository root (`worksphere-web`):

```bash
python -m unittest discover -s docker_env -v
docker compose -f docker_env/docker-compose.yml --env-file docker_env/.env.example config