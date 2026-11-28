const express = require("express");
const ctrl = require("../controllers/workController");

const router = express.Router();

router.post("/organizations", ctrl.postOrg);
router.post("/organizations/:orgId/invitations", ctrl.postInvitation);
router.post("/organizations/:orgId/teams", ctrl.postTeam);
router.post("/organizations/:orgId/projects", ctrl.postProject);
router.get("/organizations/:orgId/activities", ctrl.getActivities);

router.post("/projects/:projectId/milestones", ctrl.postMilestone);
router.post("/projects/:projectId/tasks", ctrl.postTask);

router.post("/tasks/:taskId/comments", ctrl.postComment);

module.exports = router;