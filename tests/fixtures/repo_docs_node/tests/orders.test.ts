import { repository } from "../src/orders/repository.js";
import { cancelOrder, createOrder } from "../src/orders/service.js";

beforeEach(() => repository.clear());

describe("orders", () => {
  it("cancels a pending order", () => {
    const order = createOrder("cust_1", [{ sku: "sku_1", quantity: 2 }]);
    const result = cancelOrder(order.id);
    expect(result.ok).toBe(true);
    if (result.ok) {
      expect(result.order.status).toBe("cancelled");
    }
  });

  it("rejects cancelling a shipped order", () => {
    const order = createOrder("cust_1", [{ sku: "sku_1", quantity: 1 }]);
    order.status = "shipped";
    const result = cancelOrder(order.id);
    expect(result.ok).toBe(false);
    if (!result.ok) {
      expect(result.status).toBe(409);
    }
  });
});
