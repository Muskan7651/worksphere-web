const { AppError } = require("../middleware/errorHandler");
const { store, nextId, recordActivity } = require("../repositories/store");

function getRole(req) {
  return (req.header("x-user-role") || "member").toLowerCase();
}

function ensureManagerOrAdmin(req) {
  const role = getRole(req);
  if (!["owner", "admin", "manager"].includes(role)) {
    throw new AppError(
      403,
      "FORBIDDEN",
      "Only owner, admin, or manager can perform this action"
    );
  }
  return role;
}

function createOrganization(req, input) {
  const role = getRole(req);
  const org = { id: nextId("org"), name: input.name };
  store.organizations.push(org);
  recordActivity({
    orgId: org.id,
    actorRole: role,
    action: "ORG_CREATED",
    entityType: "organization",
    entityId: org.id,
  });
  return org;
}

function createInvitation(req, orgId, input) {
  const role = ensureManagerOrAdmin(req);
  const org = store.organizations.find((o) => o.id === orgId);
  if (!org) throw new AppError(404, "NOT_FOUND", "Organization not found");

  const invite = {
    id: nextId("inv"),
    orgId,
    email: input.email,
    role: input.role,
    status: "pending",
  };
  store.invitations.push(invite);
  recordActivity({
    orgId,
    actorRole: role,
    action: "INVITATION_SENT",
    entityType: "invitation",
    entityId: invite.id,
  });
  return invite;
}

function createTeam(req, orgId, input) {
  const role = ensureManagerOrAdmin(req);
  const org = store.organizations.find((o) => o.id === orgId);
  if (!org) throw new AppError(404, "NOT_FOUND", "Organization not found");

  const team = { id: nextId("team"), orgId, name: input.name };
  store.teams.push(team);
  recordActivity({
    orgId,
    actorRole: role,
    action: "TEAM_CREATED",
    entityType: "team",
    entityId: team.id,
  });
  return team;
}

function createProject(req, orgId, input) {
  const role = ensureManagerOrAdmin(req);
  const org = store.organizations.find((o) => o.id === orgId);
  if (!org) throw new AppError(404, "NOT_FOUND", "Organization not found");

  const project = { id: nextId("proj"), orgId, name: input.name };
  store.projects.push(project);
  recordActivity({
    orgId,
    actorRole: role,
    action: "PROJECT_CREATED",
    entityType: "project",
    entityId: project.id,
  });
  return project;
}

function createMilestone(req, projectId, input) {
  const role = getRole(req);
  const project = store.projects.find((p) => p.id === projectId);
  if (!project) throw new AppError(404, "NOT_FOUND", "Project not found");

  const milestone = {
    id: nextId("ms"),
    orgId: project.orgId,
    projectId,
    name: input.name,
  };
  store.milestones.push(milestone);
  recordActivity({
    orgId: project.orgId,
    actorRole: role,
    action: "MILESTONE_CREATED",
    entityType: "milestone",
    entityId: milestone.id,
  });
  return milestone;
}

function createTask(req, projectId, input) {
  const role = getRole(req);
  const project = store.projects.find((p) => p.id === projectId);
  if (!project) throw new AppError(404, "NOT_FOUND", "Project not found");

  const task = {
    id: nextId("task"),
    orgId: project.orgId,
    projectId,
    milestoneId: input.milestoneId,
    title: input.title,
    status: input.status,
  };
  store.tasks.push(task);
  recordActivity({
    orgId: project.orgId,
    actorRole: role,
    action: "TASK_CREATED",
    entityType: "task",
    entityId: task.id,
  });
  return task;
}

function createComment(req, taskId, input) {
  const role = getRole(req);
  const task = store.tasks.find((t) => t.id === taskId);
  if (!task) throw new AppError(404, "NOT_FOUND", "Task not found");

  const comment = {
    id: nextId("cmt"),
    orgId: task.orgId,
    taskId,
    authorRole: role,
    text: input.text,
  };
  store.comments.push(comment);
  recordActivity({
    orgId: task.orgId,
    actorRole: role,
    action: "COMMENT_ADDED",
    entityType: "comment",
    entityId: comment.id,
  });
  return comment;
}

function listActivities(orgId) {
  const org = store.organizations.find((o) => o.id === orgId);
  if (!org) throw new AppError(404, "NOT_FOUND", "Organization not found");
  return store.activities.filter((a) => a.orgId === orgId);
}

module.exports = {
  createOrganization,
  createInvitation,
  createTeam,
  createProject,
  createMilestone,
  createTask,
  createComment,
  listActivities,
};