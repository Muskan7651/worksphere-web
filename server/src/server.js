const app = require("./app");

const PORT = process.env.PORT || 4000;
app.listen(PORT, () => {
  console.log(`WorkSphere API v1 running on http://localhost:${PORT}`);
});