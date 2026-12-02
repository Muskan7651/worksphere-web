# WorkSphere Production Deployment (Assessment 14)

Enforces production readiness checks across domains, HTTPS, reverse proxy routing, restricted database access, secrets management, automated backups with restore verification, health checks, structured logging, and monitoring alerts.

## Design Decisions

- **Defense in Depth at the Edge & Data Layer**: Requires HTTPS and reverse proxy termination at the ingress boundary, secret manager references rather than hardcoded credentials, and private-subnet TLS-secured database access without public exposure.
- **Verified Recovery & Observability**: Requires both automated backups and a verified restore drill before sign-off, alongside active health checks, structured logs, and error-rate alerting.
- **Safe Error Handling**: Raises explicit `DeploymentError` messages on misconfigurations or threshold breaches without leaking secrets, credentials, or stack traces.

## Run Tests

From repository root (`worksphere-web`):

```bash
python -m unittest discover -s production_deployment -v