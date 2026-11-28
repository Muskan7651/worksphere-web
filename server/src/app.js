const express = require("express");
const v1Routes = require("./routes/v1");
const { errorHandler } = require("./middleware/errorHandler");

const app = express();
app.use(express.json());

app.get("/health", (req, res) => {
  res.status(200).json({ status: "ok", service: "worksphere-api", version: "v1" });
});

app.use("/api/v1", v1Routes);
app.use(errorHandler);

module.exports = app;