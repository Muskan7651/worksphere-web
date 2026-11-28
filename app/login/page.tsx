"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { ROLE_LABELS, UserRole, saveRole } from "../session";

export default function LoginPage() {
  const router = useRouter();
  const [selectedRole, setSelectedRole] = useState<UserRole>("project_manager");

  function handleLogin(e: React.FormEvent) {
    e.preventDefault();
    saveRole(selectedRole);
    router.push("/dashboard");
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
      <h1 style={{ fontSize: "34px", fontWeight: 700, marginBottom: "12px" }}>
        WorkSphere Login
      </h1>
      <p style={{ marginBottom: "20px", color: "#cbd5e1" }}>
        Ek role chuno aur dashboard par jao:
      </p>

      <form onSubmit={handleLogin}>
        <select
          value={selectedRole}
          onChange={(e) => setSelectedRole(e.target.value as UserRole)}
          style={{
            backgroundColor: "#1e293b",
            color: "#ffffff",
            border: "1px solid #94a3b8",
            borderRadius: "6px",
            padding: "8px 12px",
            marginRight: "10px",
          }}
        >
          {Object.entries(ROLE_LABELS).map(([key, label]) => (
            <option
              key={key}
              value={key}
              style={{ backgroundColor: "#0f172a", color: "#ffffff" }}
            >
              {label}
            </option>
          ))}
        </select>

        <button
          type="submit"
          style={{
            backgroundColor: "#2563eb",
            color: "#ffffff",
            border: "none",
            borderRadius: "6px",
            padding: "8px 16px",
            fontWeight: 600,
            cursor: "pointer",
          }}
        >
          Continue to Dashboard
        </button>
      </form>
    </main>
  );
}