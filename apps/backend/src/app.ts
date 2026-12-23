import express from "express";
import { ZodError } from "zod";
import { CommerceError } from "./guardrails/food.ts";
import { commerceRoutes } from "./routes/commerce.ts";
import { routes } from "./routes/profile.ts";

export const app = express();
app.disable("x-powered-by");
app.get("/health", (_req, res) => {
  res.json({ status: "ok" });
});

app.use("/api", (_req, res, next) => {
  res.set("Cache-Control", "no-store");
  next();
}, express.json({ limit: "16kb" }), routes, commerceRoutes);

const handleError: express.ErrorRequestHandler = (error, _req, res, _next) => {
  if (error instanceof CommerceError) {
    res.status(error.status).json({code:error.message});
    return;
  }
  if (error instanceof ZodError) {
    res.status(400).json({code:"INVALID_INPUT"});
    return;
  }
  const status = [400, 413, 415].includes(error?.status) ? error.status : 503;
  res.status(status).json({ code: status === 503 ? "SERVICE_UNAVAILABLE" : "INVALID_REQUEST" });
};
app.use(handleError);
