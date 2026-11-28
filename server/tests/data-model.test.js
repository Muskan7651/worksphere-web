const { test, before, after, beforeEach } = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const http = require("node:http");

const app = require("../src/app");
const { getMigrationFiles } = require("../src/db/pool");
const { resetDataModelStore } = require("../src/repositories/dataModelRepository");

let server;
let baseUrl;

function request(method, reqPath, { body, role } = {}) {
  return new Promise((resolve, reject) => {
    const payload = body ? JSON.stringify(body) : null;
    const headers = {
      ...(payload
        ? {
            "Content-Type": "application/json",
            "Content-Length": Buffer.byteLength(payload),
          }
        : {}),
      ...(role ? { "x-user-role": role } : {}),
    };

    const req = http.request(
      `${baseUrl}${reqPath}`,
      { method, headers },
      (res) => {
        let raw = "";
        res.on("data", (chunk) => (raw += chunk));
        res.on("end", () => {
          let parsed = null;
          try {
            parsed = raw ? JSON.parse(raw) : null;
          } catch {
            parsed = raw;
          }
          resolve({ status: res.statusCode, body: parsed });
        });
      }
    );

    req.on("error", reject);
    if (payload) req.write(payload);
    req.end();
  });
}

before(async () => {
  server = http.createServer(app);
  await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
  const { port } = server.address();
  baseUrl = `http://127.0.0.1:${port}`;
});

after(async () => {
  await new Promise((resolve) => server.close(resolve));
});

beforeEach(() => {
  resetDataModelStore();
});

test("1. Migration SQL contains all required normalized tables, constraints, and indexes", () => {
  const files = getMigrationFiles();
  assert.ok(files.includes("001_init_worksphere_schema.sql"));

  const sql = fs.readFileSync(
    path.resolve(__dirname, "../db/migrations/001_init_worksphere_schema.sql"),
    "utf8"
  );

  for (const table of [
    "organizations",
    "memberships",
    "projects",
    "tasks",
    "comments",
    "attachments",
    "audit_events",
  ]) {
    assert.match(sql, new RegExp(`CREATE TABLE IF NOT EXISTS ${table}`, "i"));
  }
  assert.match(sql, /UNIQUE\s*\(org_id,\s*email\)/i);
  assert.match(sql, /UNIQUE\s*\(org_id,\s*name\)/i);
  assert.match(sql, /CREATE INDEX IF NOT EXISTS idx_audit_events_org_created/i);
});

test("2. Main success path: full tenant workflow and audit trail", async () => {
  const orgRes = await request("POST", "/api/v1/orgs", {
    body: { name: "Northstar Labs" },
    role: "owner",
  });
  assert.equal(orgRes.status, 201);
  const orgId = orgRes.body.data.id;

  const memRes = await request("POST", `/api/v1/orgs/${orgId}/memberships`, {
    body: { email: "alex@northstar.dev", role: "member" },
    role: "admin",
  });
  assert.equal(memRes.status, 201);

  const projRes = await request("POST", `/api/v1/orgs/${orgId}/projects`, {
    body: { name: "Billing Engine" },
    role: "admin",
  });
  assert.equal(projRes.status, 201);
  const projectId = projRes.body.data.id;

  const taskRes = await request(
    "POST",
    `/api/v1/orgs/${orgId}/projects/${projectId}/tasks`,
    { body: { title: "Design schema", status: "in_progress" }, role: "member" }
  );
  assert.equal(taskRes.status, 201);
  const taskId = taskRes.body.data.id;

  const cmtRes = await request(
    "POST",
    `/api/v1/orgs/${orgId}/tasks/${taskId}/comments`,
    { body: { body: "Indexes added for org_id queries" }, role: "member" }
  );
  assert.equal(cmtRes.status, 201);

  const attRes = await request(
    "POST",
    `/api/v1/orgs/${orgId}/tasks/${taskId}/attachments`,
    {
      body: {
        fileName: "erd.png",
        storageKey: "orgs/northstar/erd-v1.png",
        sizeBytes: 24500,
      },
      role: "member",
    }
  );
  assert.equal(attRes.status, 201);

  const auditRes = await request("GET", `/api/v1/orgs/${orgId}/audit-events`, {
    role: "member",
  });
  assert.equal(auditRes.status, 200);
  assert.equal(auditRes.body.data.length, 6);
});

test("3. Invalid input & duplicate constraint path: rejects bad payload (400) and duplicate membership (409)", async () => {
  const orgRes = await request("POST", "/api/v1/orgs", {
    body: { name: "Acme Tenant" },
    role: "owner",
  });
  const orgId = orgRes.body.data.id;

  const badEmail = await request("POST", `/api/v1/orgs/${orgId}/memberships`, {
    body: { email: "invalid-email", role: "member" },
    role: "admin",
  });
  assert.equal(badEmail.status, 400);
  assert.equal(badEmail.body.error.code, "VALIDATION_ERROR");

  const first = await request("POST", `/api/v1/orgs/${orgId}/memberships`, {
    body: { email: "sam@acme.io", role: "member" },
    role: "admin",
  });
  assert.equal(first.status, 201);

  const dup = await request("POST", `/api/v1/orgs/${orgId}/memberships`, {
    body: { email: "SAM@acme.io", role: "member" },
    role: "admin",
  });
  assert.equal(dup.status, 409);
  assert.equal(dup.body.error.code, "DUPLICATE_MEMBERSHIP");
});

test("4. Authorization & tenant isolation boundary: forbids member project creation (403) and blocks cross-org task access (404)", async () => {
  const orgA = await request("POST", "/api/v1/orgs", {
    body: { name: "Org Alpha" },
    role: "owner",
  });
  const orgB = await request("POST", "/api/v1/orgs", {
    body: { name: "Org Beta" },
    role: "owner",
  });

  const forbidden = await request(
    "POST",
    `/api/v1/orgs/${orgA.body.data.id}/projects`,
    { body: { name: "Secret Project" }, role: "member" }
  );
  assert.equal(forbidden.status, 403);

  const projA = await request(
    "POST",
    `/api/v1/orgs/${orgA.body.data.id}/projects`,
    { body: { name: "Alpha Core" }, role: "admin" }
  );

  // Cross-org access attempt using Org B id with Org A projectId
  const crossTenant = await request(
    "POST",
    `/api/v1/orgs/${orgB.body.data.id}/projects/${projA.body.data.id}/tasks`,
    { body: { title: "Cross-org hijack attempt" }, role: "admin" }
  );
  assert.equal(crossTenant.status, 404);
  assert.equal(crossTenant.body.error.stack, undefined);
});