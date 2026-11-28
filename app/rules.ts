export function validateProjectName(name: string): string | null {
  if (!name.trim()) {
    return "Kripya project ka naam likhein.";
  }
  return null;
}

export function canAccessDashboard(role: string | null | undefined): boolean {
  return Boolean(role && role.trim().length > 0);
}