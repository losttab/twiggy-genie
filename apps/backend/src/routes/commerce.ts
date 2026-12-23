import { Router } from "express";
import { authenticate } from "../middleware/auth.ts";
import { commerce } from "../services/commerce.ts";

export const commerceRoutes = Router();
commerceRoutes.use(authenticate);
commerceRoutes.get("/restaurants", async (req, res) => {
  res.json(await commerce(res.locals.userId).searchRestaurants(req.query));
});
commerceRoutes.get("/restaurants/:id/menu", async (req, res) => {
  res.json(await commerce(res.locals.userId).getMenu(req.params.id));
});
commerceRoutes.get("/cart", async (_req, res) => {
  res.json(await commerce(res.locals.userId).viewCart());
});
commerceRoutes.patch("/cart", async (req, res) => {
  res.json(await commerce(res.locals.userId).mutateCart(req.body));
});
commerceRoutes.post("/orders/preview", async (req, res) => {
  res.json(await commerce(res.locals.userId).previewOrder(req.body));
});
commerceRoutes.post("/orders/acknowledge", async (req, res) => {
  res.json(await commerce(res.locals.userId).acknowledgeHighValue(req.body));
});
commerceRoutes.post("/orders", async (req, res) => {
  res.status(201).json(await commerce(res.locals.userId).placeOrder(req.body));
});
commerceRoutes.get("/orders/:id", async (req, res) => {
  res.json(await commerce(res.locals.userId).trackOrder(req.params.id));
});
commerceRoutes.post("/orders/:id/cancel", async (req, res) => {
  res.json(await commerce(res.locals.userId).cancelOrder(req.params.id));
});
