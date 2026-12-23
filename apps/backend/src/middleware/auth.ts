import type { RequestHandler } from "express";
import { client } from "../services/supabase.ts";

export const authenticate: RequestHandler = async (req, res, next) => {
  const token = /^Bearer ([^\s,]+)$/i.exec(req.get("authorization") ?? "")?.[1];
  if (token) {
    const db = client(token);
    const { data, error } = await db.auth.getUser(token);
    if (!error && data.user) {
      res.locals.userId = data.user.id;
      res.locals.db = db;
      next();
      return;
    }
  }
  res.set("WWW-Authenticate", "Bearer").status(401).json({ code:"UNAUTHORIZED", error: "Invalid or missing session" });
};
