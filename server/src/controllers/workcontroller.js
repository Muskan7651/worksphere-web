const v = require("../validation/schemas");
const svc = require("../services/workService");

const postOrg = (req, res, next) => {
  try {
    res
      .status(201)
      .json({ data: svc.createOrganization(req, v.validateOrgPayload(req.body)) });
  } catch (e) {
    next(e);
  }
};

const postInvitation = (req, res, next) => {
  try {
    res.status(201).json({
      data: svc.createInvitation(
        req,
        req.params.orgId,
        v.validateInvitationPayload(req.body)
      ),
    });
  } catch (e) {
    next(e);
  }
};

const postTeam = (req, res, next) => {
  try {
    res.status(201).json({
      data: svc.createTeam(
        req,
        req.params.orgId,
        v.validateNamePayload(req.body, "name")
      ),
    });
  } catch (e) {
    next(e);
  }
};

const postProject = (req, res, next) => {
  try {
    res.status(201).json({
      data: svc.createProject(
        req,
        req.params.orgId,
        v.validateNamePayload(req.body, "name")
      ),
    });
  } catch (e) {
    next(e);
  }
};

const postMilestone = (req, res, next) => {
  try {
    res.status(201).json({
      data: svc.createMilestone(
        req,
        req.params.projectId,
        v.validateNamePayload(req.body, "name")
      ),
    });
  } catch (e) {
    next(e);
  }
};

const postTask = (req, res, next) => {
  try {
    res.status(201).json({
      data: svc.createTask(
        req,
        req.params.projectId,
        v.validateTaskPayload(req.body)
      ),
    });
  } catch (e) {
    next(e);
  }
};

const postComment = (req, res, next) => {
  try {
    res.status(201).json({
      data: svc.createComment(
        req,
        req.params.taskId,
        v.validateCommentPayload(req.body)
      ),
    });
  } catch (e) {
    next(e);
  }
};

const getActivities = (req, res, next) => {
  try {
    res.status(200).json({ data: svc.listActivities(req.params.orgId) });
  } catch (e) {
    next(e);
  }
};

module.exports = {
  postOrg,
  postInvitation,
  postTeam,
  postProject,
  postMilestone,
  postTask,
  postComment,
  getActivities,
};