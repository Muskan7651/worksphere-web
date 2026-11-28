const { AppError } = require("../middleware/errorHandler");

const ALLOWED_ROLES = ["owner", "admin", "manager", "member"];

function requireNonEmptyString(val, fieldName) {
  if (typeof val !== "string" || val.trim().length === 0) {
    throw new AppError(400, "VALIDATION_ERROR", `${fieldName} is required`);
  }
  return val.trim();
}

function validateOrgPayload(body) {
  const name = requireNonEmptyString(body?.name, "name");
  return { name };
}

function validateInvitationPayload(body) {
  const email = requireNonEmptyString(body?.email, "email");
  if (!email.includes("@")) {
    throw new AppError(400, "VALIDATION_ERROR", "email must be valid");
  }
  const role = body?.role || "member";
  if (!ALLOWED_ROLES.includes(role)) {
    throw new AppError(400, "VALIDATION_ERROR", "invalid role");
  }
  return { email: email.toLowerCase(), role };
}

function validateNamePayload(body, label = "name") {
  const name = requireNonEmptyString(body?.name, label);
  return { name };
}

function validateTaskPayload(body) {
  const title = requireNonEmptyString(body?.title, "title");
  return {
    title,
    status: body?.status || "todo",
    milestoneId: body?.milestoneId || null,
  };
}

function validateCommentPayload(body) {
  const text = requireNonEmptyString(body?.text, "text");
  return { text };
}

module.exports = {
  validateOrgPayload,
  validateInvitationPayload,
  validateNamePayload,
  validateTaskPayload,
  validateCommentPayload,
};