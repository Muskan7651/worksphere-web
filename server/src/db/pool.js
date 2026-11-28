const fs = require("node:fs");
const path = require("node:path");

const MIGRATIONS_DIR = path.resolve(__dirname, "../../db/migrations");

function getMigrationFiles() {
  if (!fs.existsSync(MIGRATIONS_DIR)) return [];
  return fs
    .readdirSync(MIGRATIONS_DIR)
    .filter((f) => f.endsWith(".sql"))
    .sort();
}

function createPgPoolIfConfigured() {
  if (!process.env.DATABASE_URL) return null;
  const { Pool } = require("pg");
  return new Pool({ connectionString: process.env.DATABASE_URL });
}

async function runMigrations(pool) {
  const files = getMigrationFiles();
  if (!pool) {
    return { mode: "memory_fallback", appliedMigrations: files };
  }

  await pool.query(`
    CREATE TABLE IF NOT EXISTS schema_migrations (
      filename TEXT PRIMARY KEY,
      applied_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
    )
  `);

  const applied = [];
  for (const file of files) {
    const existing = await pool.query(
      "SELECT filename FROM schema_migrations WHERE filename = $1",
      [file]
    );
    if (existing.rowCount === 0) {
      const sql = fs.readFileSync(path.join(MIGRATIONS_DIR, file), "utf8");
      await pool.query(sql);
      await pool.query(
        "INSERT INTO schema_migrations (filename) VALUES ($1)",
        [file]
      );
      applied.push(file);
    }
  }

  return { mode: "postgres", appliedMigrations: applied };
}

module.exports = {
  getMigrationFiles,
  createPgPoolIfConfigured,
  runMigrations,
};