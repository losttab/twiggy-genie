import { describe, expect, it, vi } from "vitest";
import { ApiError, createApi } from "../apps/frontend/lib/api";
import { resolveTheme, themeBoot, themePreference } from "../apps/frontend/lib/theme";
import { validateApiOrigin, validatePublicKey } from "../apps/frontend/next.config.mjs";
import { runInNewContext } from "node:vm";

it("proxies authenticated requests only to a secure or loopback origin", () => {
  expect(validateApiOrigin("https://api.example.test/")).toBe("https://api.example.test");
  expect(validateApiOrigin("http://127.0.0.1:8000")).toBe("http://127.0.0.1:8000");
  for (const origin of ["http://api.example.test", "https://user:secret@api.example.test", "https://api.example.test/path", "https://api.example.test/?secret=value"]) {
    expect(() => validateApiOrigin(origin)).toThrow();
  }
});
import { actionError, makeApproval, mergeHistory, recentCursor } from "../apps/frontend/lib/workspace";

const initial = { access_token: "old", user: { id: "owner" } };
const renewed = { ...initial, access_token: "new" };
const result = (session: typeof initial | null) => ({ data: { session }, error: null });
const json = (payload: unknown, status = 200) => Response.json(payload, { status });

it("rejects server keys before the Next.js public bundle is generated", () => {
  const legacy = (role: string) => "header." + Buffer.from(JSON.stringify({ role })).toString("base64url") + ".signature";
  expect(() => validatePublicKey("sb_publishable_fixture")).not.toThrow();
  expect(() => validatePublicKey(legacy("anon"))).not.toThrow();
  expect(() => validatePublicKey("sb_secret_fixture")).toThrow(/publishable or anon/);
  expect(() => validatePublicKey(legacy("service_role"))).toThrow(/publishable or anon/);
});

describe("web API client", () => {
  it("uses the bearer and safely encodes the conversation path", async () => {
    const auth = { getSession: vi.fn(async () => result(initial)), refreshSession: vi.fn() };
    const send = vi.fn(async () => json([]));
    const api = createApi(() => auth, send);
    const signal = new AbortController().signal;
    expect(await api.messages("id/with space", 4, signal)).toEqual([]);
    expect(send).toHaveBeenCalledWith("/api/genie/conversations/id%2Fwith%20space/messages?after=4",
      expect.objectContaining({ headers: { Authorization: "Bearer old" }, cache: "no-store", signal }));
  });

  it("coalesces 401 refresh and reuses the rotated bearer", async () => {
    let active = initial;
    const auth = { getSession: vi.fn(async () => result(active)), refreshSession: vi.fn(async () => {
      await Promise.resolve();
      active = renewed;
      return result(active);
    }) };
    const send = vi.fn(async (_: RequestInfo | URL, options?: RequestInit) =>
      new Headers(options?.headers).get("Authorization") === "Bearer old" ?
        json({ code: "UNAUTHORIZED" }, 401) : json(null));
    const api = createApi(() => auth, send);
    expect(await Promise.all([api.profile(), api.profile()])).toEqual([null, null]);
    expect(auth.refreshSession).toHaveBeenCalledTimes(1);
    expect(send).toHaveBeenCalledTimes(4);
  });

  it("does not retry a protected request after the account changes", async () => {
    const auth = {
      getSession: vi.fn().mockResolvedValueOnce(result(initial)).mockResolvedValue(result({
        access_token: "other", user: { id: "different" },
      })),
      refreshSession: vi.fn(),
    };
    const send = vi.fn(async () => json({ code: "UNAUTHORIZED" }, 401));
    await expect(createApi(() => auth, send).profile()).rejects.toMatchObject({ code: "UNAUTHORIZED", status: 401 });
    expect(send).toHaveBeenCalledTimes(1);
    expect(auth.refreshSession).not.toHaveBeenCalled();
  });

  it("preserves a structured error and never replays a failed transport", async () => {
    const auth = { getSession: vi.fn(async () => result(initial)), refreshSession: vi.fn() };
    const send = vi.fn()
      .mockResolvedValueOnce(json({ code: "SPENDING_LIMIT" }, 409))
      .mockRejectedValueOnce(new TypeError("Failed to fetch"));
    const api = createApi(() => auth, send);
    const action = { action: "preview_order", requestId: "uuid", expectedRevision: 1 } as const;
    await expect(api.action("thread", action)).rejects.toMatchObject({ code: "SPENDING_LIMIT", status: 409 });
    await expect(api.action("thread", action)).rejects.toMatchObject({ code: "NETWORK_ERROR", status: 0 });
    expect(send).toHaveBeenCalledTimes(2);
  });

  it("handles a canceled request before authentication and a 204 response", async () => {
    const auth = { getSession: vi.fn(async () => result(initial)), refreshSession: vi.fn() };
    const send = vi.fn(async () => new Response(null, { status: 204 }));
    const api = createApi(() => auth, send);
    const controller = new AbortController();
    controller.abort();
    await expect(api.cart(controller.signal)).rejects.toMatchObject({ name: "AbortError" });
    expect(auth.getSession).not.toHaveBeenCalled();
    await expect(api.deleteConversation("thread")).resolves.toBeUndefined();
  });

  it("rejects an anonymous session before reaching the API", async () => {
    const auth = { getSession: vi.fn(async () => result(null)), refreshSession: vi.fn() };
    const send = vi.fn();
    await expect(createApi(() => auth, send).cart()).rejects.toMatchObject({ code: "UNAUTHORIZED" });
    expect(send).not.toHaveBeenCalled();
  });
});

describe("theme initialization", () => {
  it.each([
    ["dark", false, "dark"], ["light", true, "light"],
    ["system", true, "dark"], ["unknown", false, "light"], [null, true, "dark"],
  ] as const)("uses %s preference with system dark=%s", (stored, media, expected) => {
    const dataset = {};
    runInNewContext(themeBoot, {
      localStorage: { getItem: () => stored }, matchMedia: () => ({ matches: media }),
      document: { documentElement: { dataset } },
    });
    expect(dataset).toMatchObject({ theme: expected, themePreference: themePreference(stored) });
    expect(resolveTheme(themePreference(stored), media)).toBe(expected);
  });

  it("follows system when storage is unavailable", () => {
    const dataset = {};
    runInNewContext(themeBoot, {
      localStorage: { getItem: () => { throw Error("storage unavailable"); } },
      matchMedia: () => ({ matches: true }), document: { documentElement: { dataset } },
    });
    expect(dataset).toEqual({ theme: "dark", themePreference: "system" });
  });
});

describe("chat and commerce integration", () => {
  it("keeps history ordered and replaces duplicate positions on refresh", () => {
    const row = (position: number, content: string) => ({
      position, content, role: "assistant" as const, response: null,
    });
    expect(recentCursor(32)).toBe(14);
    expect(recentCursor(2)).toBe(0);
    expect(mergeHistory([row(3, "old"), row(4, "last")], [row(1, "first"), row(3, "fresh")]))
      .toEqual([row(1, "first"), row(3, "fresh"), row(4, "last")]);
  });

  it("binds placement to the pending id and total and requires both consents", () => {
    const deadline = new Date(1000).toISOString();
    const pending = {
      action: "confirm_order" as const, pendingId: "pending", confirmationId: "checkout",
      expiresAt: deadline, approvedTotal: 2200, requiresHighValueAcknowledgement: true,
      requiresBudgetOverrunConsent: true,
    };
    expect(makeApproval(pending, true, false, 0)).toBeNull();
    expect(makeApproval(pending, false, true, 0)).toBeNull();
    expect(makeApproval(pending, true, true, 1000)).toBeNull();
    expect(makeApproval(pending, true, true, 0)).toEqual({
      action: "confirm_order", pendingId: "pending", approved: true, approvedTotal: 2200,
      acknowledgeHighValue: true, acceptBudgetOverrun: true,
    });
    expect(makeApproval({
      action: "confirm_cancel", pendingId: "cancel", orderId: "order", expiresAt: deadline,
      requiresHighValueAcknowledgement: false, requiresBudgetOverrunConsent: false,
    }, false, false, 0)).toEqual({ action: "confirm_cancel", pendingId: "cancel", approved: true });
  });

  it("uses fixed commerce routes and keeps idempotent action payloads unchanged", async () => {
    const auth = { getSession: vi.fn(async () => result(initial)), refreshSession: vi.fn() };
    const send = vi.fn(async () => json({}));
    const api = createApi(() => auth, send);
    await api.updateCart({ action: "update", dishId: "D0001", quantity: 2 });
    await api.menu("R001");
    await api.order("order");
    const prompt = { message: "Preview my order", conversationId: "thread", requestId: "stable" };
    await api.genie(prompt);
    await api.genie(prompt);
    expect(send.mock.calls.map(call => (call as unknown[])[0])).toEqual([
      "/api/cart", "/api/restaurants/R001/menu", "/api/orders/order", "/api/genie", "/api/genie",
    ]);
    expect(send).toHaveBeenNthCalledWith(1, "/api/cart", expect.objectContaining({
      method: "PATCH", body: JSON.stringify({ action: "update", dishId: "D0001", quantity: 2 }),
    }));
    expect(send.mock.calls[3]).toEqual(send.mock.calls[4]);
    expect(actionError(new ApiError("STALE_CONFIRMATION", 409, "failed"))).toMatch(/fresh preview/);
  });
});
