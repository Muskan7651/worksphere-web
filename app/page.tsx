"use client";

import { useState } from "react";

export default function HomePage() {
  const [role, setRole] = useState("team_member");
  const [projectName, setProjectName] = useState("");
  const [projects, setProjects] = useState<string[]>([]);
  const [error, setError] = useState("");

  const fieldStyle: React.CSSProperties = {
    backgroundColor: "#1e293b",
    color: "#ffffff",
    border: "1px solid #94a3b8",
    borderRadius: "6px",
    padding: "8px 12px",
    fontSize: "15px",
  };

  const optionStyle: React.CSSProperties = {
    backgroundColor: "#0f172a",
    color: "#ffffff",
  };

  function handleAddProject(e: React.FormEvent) {
    e.preventDefault();
    if (!projectName.trim()) {
      setError("Add project name.");
      return;
    }
    setError("");
    setProjects([...projects, projectName.trim()]);
    setProjectName("");
  }

  return (
    <main
      style={{
        minHeight: "100vh",
        padding: "32px",
        backgroundColor: "#090d16",
        color: "#f8fafc",
        fontFamily: "system-ui, -apple-system, sans-serif",
      }}
    >
      <h1
        style={{
          fontSize: "44px",
          fontWeight: 800,
          letterSpacing: "1px",
          fontFamily: "Georgia, 'Times New Roman', serif",
          color: "#38bdf8",
          marginBottom: "12px",
        }}
      >
        WorkSphere
      </h1>

      <p style={{ marginBottom: "18px", fontSize: "16px" }}>
        Current Role: <strong>{role}</strong>
      </p>

      <div style={{ marginBottom: "20px" }}>
        <label htmlFor="role-select" style={{ marginRight: "10px" }}>
          Roles:
        </label>
        <select
          id="role-select"
          value={role}
          onChange={(e) => setRole(e.target.value)}
          style={fieldStyle}
        >
          <option value="platform_admin" style={optionStyle}>
            Platform Admin
          </option>
          <option value="org_owner" style={optionStyle}>
            Organization Owner
          </option>
          <option value="project_manager" style={optionStyle}>
            Project Manager
          </option>
          <option value="team_member" style={optionStyle}>
            Team Member
          </option>
        </select>
      </div>

      <form onSubmit={handleAddProject} style={{ marginBottom: "16px" }}>
        <input
          type="text"
          placeholder="Project name:"
          value={projectName}
          onChange={(e) => setProjectName(e.target.value)}
          style={{ ...fieldStyle, marginRight: "10px", width: "260px" }}
        />
        <button
          type="submit"
          style={{
            backgroundColor: "#2563eb",
            color: "#ffffff",
            border: "none",
            borderRadius: "6px",
            padding: "8px 16px",
            fontSize: "15px",
            fontWeight: 600,
            cursor: "pointer",
          }}
        >
          Add Project
        </button>
      </form>

      {error && (
        <p style={{ color: "#f87171", marginBottom: "14px", fontWeight: 500 }}>
          {error}
        </p>
      )}

      <h3 style={{ fontSize: "20px", marginBottom: "8px" }}>Projects List:</h3>
      <ul style={{ paddingLeft: "20px" }}>
        {projects.map((item, index) => (
          <li key={index} style={{ marginBottom: "6px" }}>
            {item}
          </li>
        ))}
      </ul>
    </main>
  );
}