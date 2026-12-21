import { once } from "node:events";
import { expect, test } from "vitest";
import { app } from "../apps/backend/src/app.ts";

test("GET /health reports liveness without external services", async () => {
  const server = app.listen(0, "127.0.0.1");
  try {
    await once(server, "listening");
    const address = server.address();
    if (!address || typeof address === "string") throw new Error("Missing port");
    const response = await fetch(`http://127.0.0.1:${address.port}/health`);
    expect(response.status).toBe(200);
    expect(await response.json()).toEqual({ status: "ok" });
  } finally {
    await server[Symbol.asyncDispose]();
  }
});
