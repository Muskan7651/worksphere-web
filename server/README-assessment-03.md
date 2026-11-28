# WorkSphere PostgreSQL Data Model (Assessment 03)

Normalized multi-tenant PostgreSQL schema, SQL migration runner, tenant-scoped repository/service layer, and automated tests.

## Schema & Modelling Decisions

- **Normalized Entities**: `organizations`, `memberships`, `projects`, `tasks`, `comments`, `attachments`, and `audit_events` separated to eliminate data duplication.
- **Tenant Ownership (`org_id`)**: Every child table carries a non-null `org_id` foreign key referencing `organizations(id)` so queries, indexes, and authorization checks remain strictly tenant-scoped.
- **Integrity & Uniqueness Constraints**:
  - `UNIQUE (org_id, email)` on `memberships` prevents duplicate user memberships inside an organization.
  - `UNIQUE (org_id, name)` on `projects` prevents duplicate project names per tenant.
  - `UNIQUE (storage_key)` on `attachments` avoids object-storage collisions, with `CHECK (size_bytes >= 0)`.
  - `CHECK` constraints enforce valid `role` and `status` values.
- **Indexes**: Composite indexes (`idx_tasks_org_project`, `idx_comments_org_task`, `idx_attachments_org_task`, `idx_audit_events_org_created`) optimize tenant-filtered lookups and chronological audit feeds.

## Setup, Migration & Test Commands

```bash
cd server
npm install

# Run migration (uses DATABASE_URL if PostgreSQL is configured, or memory fallback)
npm run db:migrate

# Run all automated tests
npm test