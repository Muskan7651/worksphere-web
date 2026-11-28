const repo = require("../repositories/dataModelRepository");

const ALLOWED_ROLES = new Set(["owner", "admin", "manager", "member"]);
const ALLOWED_STATUSES = new Set(["pending", "active", "revoked"]);
const ALLOWED_TASK_STATUSES = new Set(["todo", "in_progress", "done"]);
const ADMIN_ROLES = new Set(["owner", "admin", "manager"]);

function makeHttpError(statusCode, code, message) {
  const err = new Error(message);
  err.statusCode = statusCode;
  err.status = statusCode;
  err.code = code;
  return err;
}

function getActorRole(req) {
  const raw = String(req.headers["x-user-role"] || "member").trim().toLowerCase();
  if (!ALLOWED_ROLES.has(raw)) {
    throw makeHttpError(403, "FORBIDDEN", "Invalid user role");
  }
  return raw;
}

function requireAdminRole(req) {
  const role = getActorRole(req);
  if (!ADMIN_ROLES.has(role)) {
    throw makeHttpError(403, "FORBIDDEN", "Insufficient role permissions");
  }
  return role;
}

function assertNonEmptyString(val, fieldName) {
  if (typeof val !== "string" || !val.trim()) {
    throw makeHttpError(400, "VALIDATION_ERROR", `${fieldName} is required`);
  }
  return val.trim();
}

function ensureOrg(orgId) {
  const org = repo.getOrganizationById(orgId);
  if (!org) {
    throw makeHttpError(404, "NOT_FOUND", "Organization not found");
  }
  return org;
}

function createOrg(req, payload) {
  const actorRole = getActorRole(req);
  const name = assertNonEmptyString(payload?.name, "name");
  return repo.createOrganization({ name, actorRole });
}

function addMembership(req, orgId, payload) {
  const actorRole = requireAdminRole(req);
  ensureOrg(orgId);

  const email = assertNonEmptyString(payload?.email, "email");
  if (!email.includes("@")) {
    throw makeHttpError(400, "VALIDATION_ERROR", "Valid email is required");
  }

  const role = String(payload?.role || "member").trim().toLowerCase();
  if (!ALLOWED_ROLES.has(role)) {
    throw makeHttpError(400, "VALIDATION_ERROR", "Invalid membership role");
  }

  const status = String(payload?.status || "active").trim().toLowerCase();
  if (!ALLOWED_STATUSES.has(status)) {
    throw makeHttpError(400, "VALIDATION_ERROR", "Invalid membership status");
  }

  return repo.createMembership({ orgId, email, role, status, actorRole });
}

function addProject(req, orgId, payload) {
  const actorRole = requireAdminRole(req);
  ensureOrg(orgId);
  const name = assertNonEmptyString(payload?.name, "name");
  return repo.createProject({ orgId, name, actorRole });
}

function addTask(req, orgId, projectId, payload) {
  const actorRole = getActorRole(req);
  ensureOrg(orgId);

  const project = repo.getProjectInOrg(orgId, projectId);
  if (!project) {
    throw makeHttpError(404, "NOT_FOUND", "Project not found in organization");
  }

  const title = assertNonEmptyString(payload?.title, "title");
  const status = String(payload?.status || "todo").trim().toLowerCase();
  if (!ALLOWED_TASK_STATUSES.has(status)) {
    throw makeHttpError(400, "VALIDATION_ERROR", "Invalid task status");
  }

  return repo.createTask({ orgId, projectId, title, status, actorRole });
}

function addComment(req, orgId, taskId, payload) {
  const actorRole = getActorRole(req);
  ensureOrg(orgId);

  const task = repo.getTaskInOrg(orgId, taskId);
  if (!task) {
    throw makeHttpError(404, "NOT_FOUND", "Task not found in organization");
  }

  const body = assertNonEmptyString(payload?.body, "body");
  return repo.createComment({
    orgId,
    taskId,
    authorRole: actorRole,
    body,
    actorRole,
  });
}

function addAttachment(req, orgId, taskId, payload) {
  const actorRole = getActorRole(req);
  ensureOrg(orgId);

  const task = repo.getTaskInOrg(orgId, taskId);
  if (!task) {
    throw makeHttpError(404, "NOT_FOUND", "Task not found in organization");
  }

  const fileName = assertNonEmptyString(payload?.fileName, "fileName");
  const storageKey = assertNonEmptyString(payload?.storageKey, "storageKey");
  const sizeBytes = Number(payload?.sizeBytes);
  if (!Number.isFinite(sizeBytes) || sizeBytes < 0) {
    throw makeHttpError(
      400,
      "VALIDATION_ERROR",
      "sizeBytes must be a non-negative number"
    );
  }

  return repo.createAttachment({
    orgId,
    taskId,
    fileName,
    storageKey,
    sizeBytes,
    actorRole,
  });
}

function getAuditEvents(req, orgId) {
  getActorRole(req);
  ensureOrg(orgId);
  return repo.listAuditEventsByOrg(orgId);
}

module.exports = {
  createOrg,
  addMembership,
  addProject,
  addTask,
  addComment,
  addAttachment,
  getAuditEvents,
};