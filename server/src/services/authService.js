const crypto = require("node:crypto");
const authRepo = require("../repositories/authRepository");

const ACCESS_SECRET = process.env.AUTH_ACCESS_SECRET || "worksphere-dev-access-secret";
const REFRESH_SECRET = process.env.AUTH_REFRESH_SECRET || "worksphere-dev-refresh-secret";
const ACCESS_TTL_SECONDS = 900; // 15 minutes
const REFRESH_TTL_MS = 7 * 24 * 60 * 60 * 1000; // 7 days

const ROLE_RANK = {
  member: 1,
  manager: 2,
  admin: 3,
  owner: 4,
};

function signToken(payloadObj, secret) {
  const encodedPayload = Buffer.from(JSON.stringify(payloadObj)).toString("base64url");
  const sig = crypto
    .createHmac("sha256", secret)
    .update(encodedPayload)
    .digest("base64url");
  return `${encodedPayload}.${sig}`;
}

function verifySignedToken(token, secret) {
  if (typeof token !== "string" || !token.includes(".")) {
    throw authRepo.makeAuthError(401, "UNAUTHORIZED", "Invalid token format");
  }
  const parts = token.split(".");
  if (parts.length !== 2) {
    throw authRepo.makeAuthError(401, "UNAUTHORIZED", "Invalid token format");
  }
  const [encodedPayload, sig] = parts;
  const expectedSig = crypto
    .createHmac("sha256", secret)
    .update(encodedPayload)
    .digest("base64url");

  const sigBuf = Buffer.from(sig);
  const expBuf = Buffer.from(expectedSig);
  if (sigBuf.length !== expBuf.length || !crypto.timingSafeEqual(sigBuf, expBuf)) {
    throw authRepo.makeAuthError(401, "UNAUTHORIZED", "Invalid token signature");
  }

  let parsed;
  try {
    parsed = JSON.parse(Buffer.from(encodedPayload, "base64url").toString("utf8"));
  } catch {
    throw authRepo.makeAuthError(401, "UNAUTHORIZED", "Malformed token payload");
  }

  if (!parsed.exp || Date.now() > parsed.exp) {
    throw authRepo.makeAuthError(401, "TOKEN_EXPIRED", "Token has expired");
  }
  return parsed;
}

function issueTokenPair(user) {
  const now = Date.now();
  const accessExp = now + ACCESS_TTL_SECONDS * 1000;
  const refreshExp = now + REFRESH_TTL_MS;
  const refreshTokenId = `rt_${crypto.randomUUID()}`;

  const accessToken = signToken(
    {
      sub: user.id,
      email: user.email,
      orgId: user.orgId,
      role: user.role,
      type: "access",
      exp: accessExp,
    },
    ACCESS_SECRET
  );

  const refreshToken = signToken(
    {
      sub: user.id,
      jti: refreshTokenId,
      orgId: user.orgId,
      type: "refresh",
      exp: refreshExp,
    },
    REFRESH_SECRET
  );

  authRepo.saveRefreshTokenRecord({
    tokenId: refreshTokenId,
    userId: user.id,
    orgId: user.orgId,
    role: user.role,
    expiresAtMs: refreshExp,
  });

  return {
    accessToken,
    refreshToken,
    tokenType: "Bearer",
    expiresIn: ACCESS_TTL_SECONDS,
    user: {
      id: user.id,
      email: user.email,
      orgId: user.orgId,
      role: user.role,
    },
  };
}

function registerUser(payload) {
  return authRepo.seedOrRegisterUser(payload || {});
}

function login({ email, password }) {
  if (typeof email !== "string" || !email.trim() || typeof password !== "string" || !password) {
    throw authRepo.makeAuthError(
      400,
      "VALIDATION_ERROR",
      "email and password are required"
    );
  }

  const user = authRepo.findUserByEmail(email);
  if (!user || !authRepo.verifyPassword(password, user.passwordHash)) {
    throw authRepo.makeAuthError(401, "INVALID_CREDENTIALS", "Invalid email or password");
  }

  return issueTokenPair(user);
}

function refreshSession({ refreshToken }) {
  if (typeof refreshToken !== "string" || !refreshToken.trim()) {
    throw authRepo.makeAuthError(400, "VALIDATION_ERROR", "refreshToken is required");
  }

  const claims = verifySignedToken(refreshToken, REFRESH_SECRET);
  if (claims.type !== "refresh" || !claims.jti) {
    throw authRepo.makeAuthError(401, "UNAUTHORIZED", "Invalid refresh token");
  }

  const stored = authRepo.getRefreshTokenRecord(claims.jti);
  if (!stored) {
    throw authRepo.makeAuthError(401, "UNAUTHORIZED", "Refresh token not recognized");
  }

  // Token reuse detection: if already revoked, revoke all tokens for this user
  if (stored.revoked) {
    authRepo.revokeAllUserRefreshTokens(stored.userId);
    throw authRepo.makeAuthError(
      401,
      "TOKEN_REVOKED",
      "Refresh token has already been revoked"
    );
  }

  if (Date.now() > stored.expiresAtMs) {
    authRepo.revokeRefreshTokenRecord(claims.jti);
    throw authRepo.makeAuthError(401, "TOKEN_EXPIRED", "Refresh token expired");
  }

  const usersMap = authRepo.__internalUsersMap;
  let matchedUser = null;
  if (usersMap && typeof usersMap.values === "function") {
    for (const u of usersMap.values()) {
      if (u.id === stored.userId) {
        matchedUser = u;
        break;
      }
    }
  }

  if (!matchedUser) {
    throw authRepo.makeAuthError(401, "UNAUTHORIZED", "User no longer exists");
  }

  const nextTokenId = `rt_${crypto.randomUUID()}`;
  authRepo.revokeRefreshTokenRecord(claims.jti, nextTokenId);

  return issueTokenPair(matchedUser);
}

function getAllUsersMap() {
  // Access internal map safely through repository helper if needed
  const testUser = authRepo.findUserByEmail("__probe__");
  void testUser;
  const repoMod = require("../repositories/authRepository");
  return repoMod.__internalUsersMap || new Map();
}

function logout({ refreshToken }) {
  if (typeof refreshToken !== "string" || !refreshToken.trim()) {
    throw authRepo.makeAuthError(400, "VALIDATION_ERROR", "refreshToken is required");
  }

  const claims = verifySignedToken(refreshToken, REFRESH_SECRET);
  if (claims.jti) {
    authRepo.revokeRefreshTokenRecord(claims.jti);
  }
  return { revoked: true };
}

function authenticateRequest(req) {
  const authHeader = req.headers["authorization"] || req.headers["Authorization"];
  if (!authHeader || !String(authHeader).startsWith("Bearer ")) {
    throw authRepo.makeAuthError(
      401,
      "UNAUTHORIZED",
      "Bearer access token is required"
    );
  }
  const token = String(authHeader).slice("Bearer ".length).trim();
  const claims = verifySignedToken(token, ACCESS_SECRET);
  if (claims.type !== "access") {
    throw authRepo.makeAuthError(401, "UNAUTHORIZED", "Invalid access token type");
  }
  return {
    userId: claims.sub,
    email: claims.email,
    orgId: claims.orgId,
    role: claims.role,
  };
}

function authorizeTenantAndRole(req, targetOrgId, minRole = "member") {
  const principal = authenticateRequest(req);

  if (targetOrgId && principal.orgId !== targetOrgId) {
    throw authRepo.makeAuthError(
      403,
      "TENANT_FORBIDDEN",
      "Access denied for requested organization"
    );
  }

  const userRank = ROLE_RANK[principal.role] || 0;
  const requiredRank = ROLE_RANK[minRole] || 0;
  if (userRank < requiredRank) {
    throw authRepo.makeAuthError(
      403,
      "INSUFFICIENT_ROLE",
      "Role does not have permission for this action"
    );
  }

  return principal;
}

module.exports = {
  registerUser,
  login,
  refreshSession,
  logout,
  authenticateRequest,
  authorizeTenantAndRole,
};