import express from "express";
import { routes } from "./routes/profile.ts";

export const app = express();
app.disable("x-powered-by");
app.get("/health", (_req, res) => {
  res.json({ status: "ok" });
});

app.use("/api", (_req, res, next) => {
  res.set("Cache-Control", "no-store");
  next();
}, express.json({ limit: "16kb" }), routes);

const handleError: express.ErrorRequestHandler = (error, _req, res, _next) => {
  const status = [400, 413, 415].includes(error?.status) ? error.status : 503;
  res.status(status).json({ error: status === 503 ? "Service unavailable" : "Invalid request" });
};
app.use(handleError);
