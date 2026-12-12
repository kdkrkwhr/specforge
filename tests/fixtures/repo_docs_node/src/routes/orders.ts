import { Router } from "express";
import { z } from "zod";

import { cancelOrder, createOrder, getOrder } from "../orders/service.js";

export const ordersRouter = Router();

const createSchema = z.object({
  customerId: z.string().min(1),
  items: z.array(z.object({ sku: z.string(), quantity: z.number().int().positive() })).min(1),
});

ordersRouter.get("/:id", (req, res) => {
  const order = getOrder(req.params.id);
  if (!order) {
    res.status(404).json({ error: { code: "not_found", message: "order not found" } });
    return;
  }
  res.json(order);
});

ordersRouter.post("/", (req, res) => {
  const parsed = createSchema.safeParse(req.body);
  if (!parsed.success) {
    res.status(400).json({ error: { code: "invalid_body", message: parsed.error.message } });
    return;
  }
  res.status(201).json(createOrder(parsed.data.customerId, parsed.data.items));
});

ordersRouter.post("/:id/cancel", (req, res) => {
  const result = cancelOrder(req.params.id);
  if (!result.ok) {
    res.status(result.status).json({ error: { code: result.code, message: result.message } });
    return;
  }
  res.json(result.order);
});
