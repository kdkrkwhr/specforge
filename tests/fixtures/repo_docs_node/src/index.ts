import express from "express";

import { ordersRouter } from "./routes/orders.js";

const app = express();
app.use(express.json());
app.use("/orders", ordersRouter);

const port = Number(process.env.PORT ?? 3000);
app.listen(port, () => {
  console.log(`orders-api listening on ${port}`);
});

export { app };
