const { createPgPoolIfConfigured, runMigrations } = require("./pool");

(async () => {
  const pool = createPgPoolIfConfigured();
  try {
    const result = await runMigrations(pool);
    console.log("Migration result:", result);
  } finally {
    if (pool) await pool.end();
  }
})().catch((err) => {
  console.error("Migration failed:", err.message);
  process.exit(1);
});