const crypto = require("node:crypto");

const state = {
  organizations: new Map(),
  memberships: new Map(),
  projects: new Map(),
  tasks: new Map(),
  comments: new Map(),
  attachments: new Map(),
  auditEvents: [],
};

function makeId(prefix) {
  return `${prefix}_${crypto.randomUUID().slice(0, 8)}`;
}

function makeConflictError(code, message) {
  const err = new Error(message);
  err.statusCode = 409;
  err.status = 409;
  err.code = code;
  return err;
}

function resetDataModelStore() {
  state.organizations.clear();
  state.memberships.clear();
  state.projects.clear();
  state.tasks.clear();
  state.comments.clear();
  state.attachments.clear();
  state.auditEvents.length = 0;
}

function recordAuditEvent({ orgId, actorRole, action, entityType, entityId }) {
  const event = {
    id: makeId("aud"),
    orgId,
    actorRole: actorRole || "member",
    action,
    entityType,
    entityId,
    createdAt: new Date().toISOString(),
  };
  state.auditEvents.push(event);
  return event;
}

function createOrganization({ name, actorRole }) {
  const id = makeId("org");
  const org = { id, name, createdAt: new Date().toISOString() };
  state.organizations.set(id, org);
  recordAuditEvent({
    orgId: id,
    actorRole,
    action: "organization.created",
    entityType: "organization",
    entityId: id,
  });
  return org;
}

function getOrganizationById(orgId) {
  return state.organizations.get(orgId) || null;
}

function createMembership({ orgId, email, role, status, actorRole }) {
  const normalizedEmail = email.trim().toLowerCase();
  for (const m of state.memberships.values()) {
    if (m.orgId === orgId && m.email === normalizedEmail) {
      throw makeConflictError(
        "DUPLICATE_MEMBERSHIP",
        "Membership already exists for this email in organization"
      );
    }
  }
  const id = makeId("mem");
  const item = {
    id,
    orgId,
    email: normalizedEmail,
    role,
    status: status || "active",
    createdAt: new Date().toISOString(),
  };
  state.memberships.set(id, item);
  recordAuditEvent({
    orgId,
    actorRole,
    action: "membership.created",
    entityType: "membership",
    entityId: id,
  });
  return item;
}

function createProject({ orgId, name, actorRole }) {
  const normalizedName = name.trim();
  for (const p of state.projects.values()) {
    if (p.orgId === orgId && p.name.toLowerCase() === normalizedName.toLowerCase()) {
      throw makeConflictError(
        "DUPLICATE_PROJECT",
        "Project name already exists in this organization"
      );
    }
  }
  const id = makeId("prj");
  const project = {
    id,
    orgId,
    name: normalizedName,
    createdAt: new Date().toISOString(),
  };
  state.projects.set(id, project);
  recordAuditEvent({
    orgId,
    actorRole,
    action: "project.created",
    entityType: "project",
    entityId: id,
  });
  return project;
}

function getProjectInOrg(orgId, projectId) {
  const project = state.projects.get(projectId);
  if (!project || project.orgId !== orgId) return null;
  return project;
}

function createTask({ orgId, projectId, title, status, actorRole }) {
  const id = makeId("tsk");
  const task = {
    id,
    orgId,
    projectId,
    title: title.trim(),
    status: status || "todo",
    createdAt: new Date().toISOString(),
  };
  state.tasks.set(id, task);
  recordAuditEvent({
    orgId,
    actorRole,
    action: "task.created",
    entityType: "task",
    entityId: id,
  });
  return task;
}

function getTaskInOrg(orgId, taskId) {
  const task = state.tasks.get(taskId);
  if (!task || task.orgId !== orgId) return null;
  return task;
}

function createComment({ orgId, taskId, authorRole, body, actorRole }) {
  const id = makeId("cmt");
  const comment = {
    id,
    orgId,
    taskId,
    authorRole: authorRole || actorRole || "member",
    body: body.trim(),
    createdAt: new Date().toISOString(),
  };
  state.comments.set(id, comment);
  recordAuditEvent({
    orgId,
    actorRole,
    action: "comment.created",
    entityType: "comment",
    entityId: id,
  });
  return comment;
}

function createAttachment({ orgId, taskId, fileName, storageKey, sizeBytes, actorRole }) {
  const normalizedKey = storageKey.trim();
  for (const att of state.attachments.values()) {
    if (att.storageKey === normalizedKey) {
      throw makeConflictError(
        "DUPLICATE_STORAGE_KEY",
        "Attachment storage_key already exists"
      );
    }
  }
  const id = makeId("att");
  const attachment = {
    id,
    orgId,
    taskId,
    fileName: fileName.trim(),
    storageKey: normalizedKey,
    sizeBytes,
    createdAt: new Date().toISOString(),
  };
  state.attachments.set(id, attachment);
  recordAuditEvent({
    orgId,
    actorRole,
    action: "attachment.created",
    entityType: "attachment",
    entityId: id,
  });
  return attachment;
}

function listAuditEventsByOrg(orgId) {
  return state.auditEvents.filter((e) => e.orgId === orgId);
}

module.exports = {
  resetDataModelStore,
  createOrganization,
  getOrganizationById,
  createMembership,
  createProject,
  getProjectInOrg,
  createTask,
  getTaskInOrg,
  createComment,
  createAttachment,
  listAuditEventsByOrg,
};