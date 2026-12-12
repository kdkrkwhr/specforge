import type { Order } from "./service.js";

const store = new Map<string, Order>();

export const repository = {
  find(id: string): Order | undefined {
    return store.get(id);
  },
  save(order: Order): Order {
    store.set(order.id, order);
    return order;
  },
  clear(): void {
    store.clear();
  },
};
