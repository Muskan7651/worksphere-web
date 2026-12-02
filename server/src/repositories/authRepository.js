const crypto = require("node:crypto");

const authState = {
  usersByEmail: new Map(),
  refreshTokens: new Map(),
};

function makeId(prefix) {
  return `${prefix}_${crypto.randomUUID().slice(0, 8)}`;
}

function makeAuthError(statusCode, code, message) {
  const err = new Error(message);
  err.statusCode = statusCode;
  err.status = statusCode;
  err.code = code;
  return err;
}

function hashPassword(password, salt = crypto.randomBytes(16).toString("hex")) {
  const derived = crypto.scryptSync(password, salt, 64).toString("hex");
  return `${salt}:${derived}`;
}

function verifyPassword(password, storedHash) {
  const parts = String(storedHash || "").split(":");
  if (parts.length !== 2) return false;
  const [salt, keyHex] = parts;
  const keyBuf = Buffer.from(keyHex, "hex");
  const derivedBuf = crypto.scryptSync(password, salt, 64);
  if (keyBuf.length !== derivedBuf.length) return false;
  return crypto.timingSafeEqual(keyBuf, derivedBuf);
}

function resetAuthStore() {
  authState.usersByEmail.clear();
  authState.refreshTokens.clear();
}

function seedOrRegisterUser({ email, password, orgId, role = "member" }) {
  const normalizedEmail = String(email || "").trim().toLowerCase();
  if (!normalizedEmail) {
    throw makeAuthError(400, "VALIDATION_ERROR", "email is required");
  }
  if (typeof password !== "string" || password.length < 6) {
    throw makeAuthError(
      400,
      "VALIDATION_ERROR",
      "password must be at least 6 characters"
    );
  }
  if (!orgId || typeof orgId !== "string") {
    throw makeAuthError(400, "VALIDATION_ERROR", "orgId is required");
  }

  if (authState.usersByEmail.has(normalizedEmail)) {
    throw makeAuthError(409, "DUPLICATE_USER", "User already exists");
  }

  const user = {
    id: makeId("usr"),
    email: normalizedEmail,
    passwordHash: hashPassword(password),
    orgId,
    role,
    createdAt: new Date().toISOString(),
  };
  authState.usersByEmail.set(normalizedEmail, user);
  return {
    id: user.id,
    email: user.email,
    orgId: user.orgId,
    role: user.role,
  };
}

function findUserByEmail(email) {
  const normalizedEmail = String(email || "").trim().toLowerCase();
  return authState.usersByEmail.get(normalizedEmail) || null;
}

function saveRefreshTokenRecord({ tokenId, userId, orgId, role, expiresAtMs }) {
  const record = {
    tokenId,
    userId,
    orgId,
    role,
    expiresAtMs,
    revoked: false,
    replacedBy: null,
  };
  authState.refreshTokens.set(tokenId, record);
  return record;
}

function getRefreshTokenRecord(tokenId) {
  return authState.refreshTokens.get(tokenId) || null;
}

function revokeRefreshTokenRecord(tokenId, replacedBy = null) {
  const rec = authState.refreshTokens.get(tokenId);
  if (!rec) return null;
  rec.revoked = true;
  if (replacedBy) rec.replacedBy = replacedBy;
  return rec;
}

function revokeAllUserRefreshTokens(userId) {
  for (const rec of authState.refreshTokens.values()) {
    if (rec.userId === userId) {
      rec.revoked = true;
    }
  }
}

module.exports = {
  makeAuthError,
  verifyPassword,
  resetAuthStore,
  seedOrRegisterUser,
  findUserByEmail,
  saveRefreshTokenRecord,
  getRefreshTokenRecord,
  revokeRefreshTokenRecord,
  revokeAllUserRefreshTokens,
  __internalUsersMap: authState.usersByEmail,
};