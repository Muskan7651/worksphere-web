# WorkSphere CI/CD Pipeline (Assessment 11)

Defines automated GitHub Actions CI/CD workflows covering lint/compile checks, automated unit tests, dependency/security checks, Docker configuration validation, staging deployment, approval-gated production release, and rollback planning.

## Design Decisions

- **Fail-Fast Stage Gating**: Linting and compilation run before unit tests, security/dependency checks, and Docker validation so broken builds stop early.
- **Staging Before Gated Production**: Production releases require verified staging checks and explicit environment approval (`environment: production`), with rollback support to a known healthy release.
- **Safe Error Handling**: Pipeline gate and rollback validators raise clear domain errors without exposing secrets or stack traces.

## Run Tests

From repository root (`worksphere-web`):

```bash
python -m unittest discover -s cicd_pipeline -v