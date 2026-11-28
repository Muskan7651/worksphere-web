import assert from "node:assert/strict";
import test from "node:test";
import { canAccessDashboard, validateProjectName } from "./rules.ts";

test("empty project name returns validation error", () => {
  assert.equal(validateProjectName(""), "Kripya project ka naam likhein.");
  assert.equal(validateProjectName("   "), "Kripya project ka naam likhein.");
});

test("valid project name passes validation", () => {
  assert.equal(validateProjectName("WorkSphere Core"), null);
});

test("dashboard access requires a role", () => {
  assert.equal(canAccessDashboard(null), false);
  assert.equal(canAccessDashboard(""), false);
  assert.equal(canAccessDashboard("project_manager"), true);
});