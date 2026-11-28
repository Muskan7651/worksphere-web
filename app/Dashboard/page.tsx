"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import {
  ROLE_LABELS,
  UserRole,
  clearRole,
  getSavedRole,
} from "../session";

const ROLE_CARDS: Record<UserRole, string[]> = {
  platform_admin: [
    "All Organizations Overview",
    "System Health & Audit Logs",
  ],
  org_owner: [
    "Organization Settings & Billing",
    "Invite Team Members & Manage Roles",
  ],
  project_manager: [
    "Create & Assign Projects / Milestones",
    "Track Team Tasks & Deadlines",
  ],
  team_member: [
    "My Assigned Tasks",
    "Add Task Updates & Comments",
  ],
};

export default function DashboardPage() {
  const [role, setRole] = useState<UserRole | null>(null);
  const [checked, setChecked] = useState(false);

  useEffect(() => {
    setRole(getSavedRole());
    setChecked(true);
  }, []);

  function handleLogout() {
    clearRole();
    setRole(null);
  }

  if (!checked) {
    return (
      <main style={{ padding: "32px", color: "#f8fafc", backgroundColor: "#090d16", minHeight: "100vh" }}>
        <p>Checking access...</p>
      </main>
    );
  }

  if (!role) {
    return (
      <main style={{ padding: "32px", color: "#f8fafc", backgroundColor: "#090d16", minHeight: "100vh" }}>
        <h1 style={{ fontSize: "28px", marginBottom: "10px" }}>Access Restricted</h1>
        <p style={{ color: "#fca5a5", marginBottom: "16px" }}>
          Yeh page protected hai. Dashboard dekhne ke liye pehle login/role select karo.
        </p>
        <Link
          href="/login"
          style={{
            backgroundColor: "#2563eb",
            color: "#ffffff",
            padding: "8px 14px",
            borderRadius: "6px",
            textDecoration: "none",
          }}
        >
          Go to Login
        </Link>
      </main>
    );
  }

  return (
    <main
      style={{
        minHeight: "100vh",
        padding: "32px",
        backgroundColor: "#090d16",
        color: "#f8fafc",
        fontFamily: "system-ui, sans-serif",
      }}
    >
      <nav style={{ display: "flex", gap: "16px", marginBottom: "24px" }}>
        <Link href="/" style={{ color: "#38bdf8" }}>Home</Link>
        <Link href="/dashboard" style={{ color: "#38bdf8" }}>Dashboard</Link>
        <Link href="/login" style={{ color: "#38bdf8" }}>Switch Role</Link>
        <button
          onClick={handleLogout}
          style={{
            backgroundColor: "#dc2626",
            color: "#ffffff",
            border: "none",
            borderRadius: "6px",
            padding: "4px 10px",
            cursor: "pointer",
          }}
        >
          Logout
        </button>
      </nav>

      <h1 style={{ fontSize: "34px", fontWeight: 700, marginBottom: "8px" }}>
        Dashboard — {ROLE_LABELS[role]}
      </h1>
      <p style={{ color: "#cbd5e1", marginBottom: "20px" }}>
        Aapke role ke hisaab se available sections:
      </p>

      <ul style={{ paddingLeft: "20px" }}>
        {ROLE_CARDS[role].map((item, idx) => (
          <li key={idx} style={{ marginBottom: "8px", fontSize: "17px" }}>
            {item}
          </li>
        ))}
      </ul>
    </main>
  );
}
