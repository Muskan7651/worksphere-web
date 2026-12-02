const { test, before, after, beforeEach } = require("node:test");
const assert = require("node:assert/strict");
const http = require("node:http");

const app = require("../src/app");
const { resetAuthStore } = require("../src/repositories/authRepository");
const authService = require("../src/services/authService");

let server;
let baseUrl;

function request(method, reqPath, { body, token } = {}) {
  return new Promise((resolve, reject) => {
    const payload = body ? JSON.stringify(body) : null;
    const headers = {
      ...(payload
        ? {
            "Content-Type": "application/json",
            "Content-Length": Buffer.byteLength(payload),
          }
        : {}),
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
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
  resetAuthStore();
});

test("1. Main success path: login, access protected route, rotate refresh token, and logout", async () => {
  authService.registerUser({
    email: "admin@org-a.dev",
    password: "Password123!",
    orgId: "org_a",
    role: "admin",
  });

  const loginRes = await request("POST", "/api/v1/auth/login", {
    body: { email: "admin@org-a.dev", password: "Password123!" },
  });
  assert.equal(loginRes.status, 200);
  assert.ok(loginRes.body.data.accessToken);
  assert.ok(loginRes.body.data.refreshToken);

  const projRes = await request("POST", "/api/v1/auth/orgs/org_a/projects", {
    token: loginRes.body.data.accessToken,
    body: { name: "Auth Rollout" },
  });
  assert.equal(projRes.status, 201);

  const refreshRes = await request("POST", "/api/v1/auth/refresh", {
    body: { refreshToken: loginRes.body.data.refreshToken },
  });
  assert.equal(refreshRes.status, 200);
  assert.ok(refreshRes.body.data.accessToken);
  assert.ok(refreshRes.body.data.refreshToken);
  assert.notEqual(
    refreshRes.body.data.refreshToken,
    loginRes.body.data.refreshToken
  );

  const logoutRes = await request("POST", "/api/v1/auth/logout", {
    body: { refreshToken: refreshRes.body.data.refreshToken },
  });
  assert.equal(logoutRes.status, 200);
  assert.equal(logoutRes.body.data.revoked, true);
});

test("2. Invalid input & bad credentials: rejects missing fields (400) and wrong password (401)", async () => {
  authService.registerUser({
    email: "user@org-a.dev",
    password: "Password123!",
    orgId: "org_a",
    role: "member",
  });

  const missingRes = await request("POST", "/api/v1/auth/login", {
    body: { email: "user@org-a.dev" },
  });
  assert.equal(missingRes.status, 400);
  assert.equal(missingRes.body.error.code, "VALIDATION_ERROR");

  const badPassRes = await request("POST", "/api/v1/auth/login", {
    body: { email: "user@org-a.dev", password: "WrongPassword" },
  });
  assert.equal(badPassRes.status, 401);
  assert.equal(badPassRes.body.error.code, "INVALID_CREDENTIALS");
});

test("3. Authorization & tenant boundary: blocks member role (403) and cross-org access (403)", async () => {
  authService.registerUser({
    email: "member@org-a.dev",
    password: "Password123!",
    orgId: "org_a",
    role: "member",
  });

  const loginRes = await request("POST", "/api/v1/auth/login", {
    body: { email: "member@org-a.dev", password: "Password123!" },
  });
  const token = loginRes.body.data.accessToken;

  const roleDenied = await request("POST", "/api/v1/auth/orgs/org_a/projects", {
    token,
    body: { name: "Restricted Project" },
  });
  assert.equal(roleDenied.status, 403);
  assert.equal(roleDenied.body.error.code, "INSUFFICIENT_ROLE");

  const crossOrgDenied = await request(
    "POST",
    "/api/v1/auth/orgs/org_b/projects",
    {
      token,
      body: { name: "Other Org Project" },
    }
  );
  assert.equal(crossOrgDenied.status, 403);
  assert.equal(crossOrgDenied.body.error.code, "TENANT_FORBIDDEN");
});

test("4. Failure / reuse path: rejects reused rotated refresh token (401)", async () => {
  authService.registerUser({
    email: "admin@org-a.dev",
    password: "Password123!",
    orgId: "org_a",
    role: "admin",
  });

  const loginRes = await request("POST", "/api/v1/auth/login", {
    body: { email: "admin@org-a.dev", password: "Password123!" },
  });
  const oldRefresh = loginRes.body.data.refreshToken;

  const firstRefresh = await request("POST", "/api/v1/auth/refresh", {
    body: { refreshToken: oldRefresh },
  });
  assert.equal(firstRefresh.status, 200);

  // Replaying already-rotated refresh token must fail with 401
  const replayAttempt = await request("POST", "/api/v1/auth/refresh", {
    body: { refreshToken: oldRefresh },
  });
  assert.equal(replayAttempt.status, 401);
  assert.equal(replayAttempt.body.error.code, "TOKEN_REVOKED");
});