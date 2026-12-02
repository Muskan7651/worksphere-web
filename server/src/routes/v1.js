const express = require("express");
const ctrl = require("../controllers/workController");
const dm = require("../services/dataModelService");

const router = express.Router();

router.post("/organizations", ctrl.postOrg);
router.post("/organizations/:orgId/invitations", ctrl.postInvitation);
router.post("/organizations/:orgId/teams", ctrl.postTeam);
router.post("/organizations/:orgId/projects", ctrl.postProject);
router.get("/organizations/:orgId/activities", ctrl.getActivities);

router.post("/projects/:projectId/milestones", ctrl.postMilestone);
router.post("/projects/:projectId/tasks", ctrl.postTask);

router.post("/tasks/:taskId/comments", ctrl.postComment);

// Assessment 03 — Normalized PostgreSQL Data Model routes
router.post("/orgs", (req, res, next) => {
  try {
    res.status(201).json({ data: dm.createOrg(req, req.body) });
  } catch (e) {
    next(e);
  }
});

router.post("/orgs/:orgId/memberships", (req, res, next) => {
  try {
    res.status(201).json({ data: dm.addMembership(req, req.params.orgId, req.body) });
  } catch (e) {
    next(e);
  }
});

router.post("/orgs/:orgId/projects", (req, res, next) => {
  try {
    res.status(201).json({ data: dm.addProject(req, req.params.orgId, req.body) });
  } catch (e) {
    next(e);
  }
});

router.post("/orgs/:orgId/projects/:projectId/tasks", (req, res, next) => {
  try {
    res.status(201).json({
      data: dm.addTask(req, req.params.orgId, req.params.projectId, req.body),
    });
  } catch (e) {
    next(e);
  }
});

router.post("/orgs/:orgId/tasks/:taskId/comments", (req, res, next) => {
  try {
    res.status(201).json({
      data: dm.addComment(req, req.params.orgId, req.params.taskId, req.body),
    });
  } catch (e) {
    next(e);
  }
});

router.post("/orgs/:orgId/tasks/:taskId/attachments", (req, res, next) => {
  try {
    res.status(201).json({
      data: dm.addAttachment(req, req.params.orgId, req.params.taskId, req.body),
    });
  } catch (e) {
    next(e);
  }
});

router.get("/orgs/:orgId/audit-events", (req, res, next) => {
  try {
    res.status(200).json({ data: dm.getAuditEvents(req, req.params.orgId) });
  } catch (e) {
    next(e);
  }
});
const authService = require("../services/authService");
const authRepo = require("../repositories/authRepository");

router.post("/auth/register", (req, res, next) => {
  try {
    const user = authService.registerUser(req.body);
    res.status(201).json({ data: user });
  } catch (e) {
    next(e);
  }
});

router.post("/auth/login", (req, res, next) => {
  try {
    const session = authService.login(req.body || {});
    res.status(200).json({ data: session });
  } catch (e) {
    next(e);
  }
});

router.post("/auth/refresh", (req, res, next) => {
  try {
    const session = authService.refreshSession(req.body || {});
    res.status(200).json({ data: session });
  } catch (e) {
    next(e);
  }
});

router.post("/auth/logout", (req, res, next) => {
  try {
    const result = authService.logout(req.body || {});
    res.status(200).json({ data: result });
  } catch (e) {
    next(e);
  }
});

router.post("/auth/orgs/:orgId/projects", (req, res, next) => {
  try {
    const principal = authService.authorizeTenantAndRole(
      req,
      req.params.orgId,
      "admin"
    );
    const name = String(req.body?.name || "").trim();
    if (!name) {
      throw authRepo.makeAuthError(400, "VALIDATION_ERROR", "name is required");
    }
    res.status(201).json({
      data: {
        id: `prj_${Date.now()}`,
        orgId: req.params.orgId,
        name,
        createdBy: principal.userId,
        actorRole: principal.role,
      },
    });
  } catch (e) {
    next(e);
  }
});
module.exports = router;