# WorkSphere Git & Engineering Collaboration (Assessment 10)

Establishes clean Git branching conventions, meaningful commit standards, code ownership (`CODEOWNERS`), pull request review checklists, issue templates, conflict-free merge validation, and automated collaboration checks.

## Design Decisions

- **Feature Branches & Protected `main`**: Development happens on scoped branches (`feat/*`, `fix/*`, `docs/*`, `chore/*`) rather than committing directly to protected branches.
- **Code Ownership & Review Checklists**: `.github/CODEOWNERS` and `.github/PULL_REQUEST_TEMPLATE.md` enforce clear review accountability, test verification, and safe error/input handling before merging.
- **Issue Tracking & Conflict Prevention**: Standardized bug and feature issue templates plus automated PR checklist validation prevent incomplete or conflict-ridden merges.

## Run Tests

From repository root (`worksphere-web`):

```bash
python -m unittest discover -s git_collaboration -v