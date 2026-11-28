export type UserRole =
  | "platform_admin"
  | "org_owner"
  | "project_manager"
  | "team_member";

export const ROLE_LABELS: Record<UserRole, string> = {
  platform_admin: "Platform Admin",
  org_owner: "Organization Owner",
  project_manager: "Project Manager",
  team_member: "Team Member",
};

export function getSavedRole(): UserRole | null {
  if (typeof window === "undefined") return null;
  const value = window.localStorage.getItem("ws_role") as UserRole | null;
  return value;
}

export function saveRole(role: UserRole) {
  if (typeof window === "undefined") return;
  window.localStorage.setItem("ws_role", role);
}

export function clearRole() {
  if (typeof window === "undefined") return;
  window.localStorage.removeItem("ws_role");
}