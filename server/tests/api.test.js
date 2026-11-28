const { test, before, after, beforeEach } = require("node:test");
const assert = require("node:assert/strict");
const http = require("node:http");

const app = require("../src/app");
const { resetStore } = require("../src/repositories/store");

let server;
let baseUrl;

function request(method, path, { body, role } = {}) {
  return new Promise((resolve, reject) => {
    const payload = body ? JSON.stringify(body) : null;
    const headers = {
      ...(payload ? { "Content-Type": "application/json", "Content-Length": Buffer.byteLength(payload) } : {}),
      ...(role ? { "x-user-role": role } : {}),
    };

    const req = http.request(
      `${baseUrl}${path}`,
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
  resetStore();
});

test("1. Main success path: create org, invite, team, project, milestone, task, comment, and fetch activities", async () => {
  const orgRes = await request("POST", "/api/v1/organizations", {
    body: { name: "Acme Corp" },
    role: "owner",
  });
  assert.equal(orgRes.status, 201);
  const orgId = orgRes.body.data.id;

  const invRes = await request("POST", `/api/v1/organizations/${orgId}/invitations`, {
    body: { email: "dev@acme.io", role: "member" },
    role: "admin",
  });
  assert.equal(invRes.status, 201);

  const teamRes = await request("POST", `/api/v1/organizations/${orgId}/teams`, {
    body: { name: "Platform Team" },
    role: "manager",
  });
  assert.equal(teamRes.status, 201);

  const projRes = await request("POST", `/api/v1/organizations/${orgId}/projects`, {
    body: { name: "Core API" },
    role: "admin",
  });
  assert.equal(projRes.status, 201);
  const projectId = projRes.body.data.id;

  const msRes = await request("POST", `/api/v1/projects/${projectId}/milestones`, {
    body: { name: "v1 Launch" },
    role: "member",
  });
  assert.equal(msRes.status, 201);

  const taskRes = await request("POST", `/api/v1/projects/${projectId}/tasks`, {
    body: { title: "Set up Express routes", milestoneId: msRes.body.data.id },
    role: "member",
  });
  assert.equal(taskRes.status, 201);
  const taskId = taskRes.body.data.id;

  const cmtRes = await request("POST", `/api/v1/tasks/${taskId}/comments`, {
    body: { text: "Routes layer wired up" },
    role: "member",
  });
  assert.equal(cmtRes.status, 201);

  const actRes = await request("GET", `/api/v1/organizations/${orgId}/activities`);
  assert.equal(actRes.status, 200);
  assert.equal(actRes.body.data.length, 7);
});

test("2. Invalid input path: returns 400 with safe validation error", async () => {
  const res = await request("POST", "/api/v1/organizations", {
    body: { name: "   " },
  });
  assert.equal(res.status, 400);
  assert.equal(res.body.error.code, "VALIDATION_ERROR");
  assert.equal(res.body.error.stack, undefined);
});

test("3. Authorization boundary: member cannot create team or project (returns 403)", async () => {
  const orgRes = await request("POST", "/api/v1/organizations", {
    body: { name: "Restricted Org" },
    role: "owner",
  });
  const orgId = orgRes.body.data.id;

  const forbiddenRes = await request("POST", `/api/v1/organizations/${orgId}/projects`, {
    body: { name: "Unauthorized Project" },
    role: "member",
  });
  assert.equal(forbiddenRes.status, 403);
  assert.equal(forbiddenRes.body.error.code, "FORBIDDEN");
});

test("4. Failure / not-found path: missing organization returns 404 without stack trace", async () => {
  const res = await request("GET", "/api/v1/organizations/org_999/activities");
  assert.equal(res.status, 404);
  assert.equal(res.body.error.code, "NOT_FOUND");
  assert.equal(res.body.error.stack, undefined);
});