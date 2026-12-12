import { repository } from "./repository.js";

export type OrderStatus = "pending" | "paid" | "shipped" | "delivered" | "cancelled";

export interface Order {
  id: string;
  customerId: string;
  status: OrderStatus;
  items: Array<{ sku: string; quantity: number }>;
}

let sequence = 0;

export function getOrder(id: string): Order | undefined {
  return repository.find(id);
}

export function createOrder(customerId: string, items: Order["items"]): Order {
  sequence += 1;
  const order: Order = { id: `ord_${sequence}`, customerId, status: "pending", items };
  return repository.save(order);
}

export function cancelOrder(
  id: string,
): { ok: true; order: Order } | { ok: false; status: number; code: string; message: string } {
  const order = repository.find(id);
  if (!order) {
    return { ok: false, status: 404, code: "not_found", message: "order not found" };
  }
  if (order.status === "shipped" || order.status === "delivered") {
    return { ok: false, status: 409, code: "already_shipped", message: "order already shipped" };
  }
  if (order.status === "cancelled") {
    return { ok: false, status: 409, code: "already_cancelled", message: "order already cancelled" };
  }
  order.status = "cancelled";
  return { ok: true, order: repository.save(order) };
}
