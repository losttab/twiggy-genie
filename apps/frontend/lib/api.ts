import type {
  ActionControl, Cart, CartChange, Conversation, ConversationMessage, GeniePrompt, GenieResponse,
  OrderDetails, Profile, ProfileUpdate, Restaurant,
} from "./contracts";

type Session = { access_token: string; user: { id: string } };
type Auth = {
  getSession(): Promise<{ data: { session: Session | null }; error: unknown }>;
  refreshSession(): Promise<{ data: { session: Session | null }; error: unknown }>;
};

export class ApiError extends Error {
  constructor(readonly code: string, readonly status: number, message: string) {
    super(message);
    this.name = "ApiError";
  }
}

const unauthorized = () => new ApiError("UNAUTHORIZED", 401, "Your session has expired. Log in again.");

export function createApi(auth: () => Auth, send: typeof fetch = fetch) {
  let refreshing: { owner: string; value: Promise<Session | null> } | undefined;

  async function session(signal?: AbortSignal) {
    signal?.throwIfAborted();
    try {
      const { data, error } = await auth().getSession();
      signal?.throwIfAborted();
      if (error) throw error;
      return data.session;
    } catch {
      signal?.throwIfAborted();
      throw new ApiError("AUTH_UNAVAILABLE", 0, "Could not restore your session. Try again.");
    }
  }

  async function renew(previous: Session, signal?: AbortSignal) {
    const current = await session(signal);
    if (!current || current.user.id !== previous.user.id) throw unauthorized();
    if (current.access_token !== previous.access_token) return current;

    if (refreshing?.owner !== previous.user.id) {
      const pending = auth().refreshSession().then(({ data, error }) => error ? null : data.session)
        .catch(() => null).finally(() => {
          if (refreshing?.value === pending) refreshing = undefined;
        });
      refreshing = { owner: previous.user.id, value: pending };
    }
    const refreshed = await refreshing.value;
    signal?.throwIfAborted();
    if (!refreshed || refreshed.user.id !== previous.user.id) throw unauthorized();
    const active = await session(signal);
    if (!active || active.user.id !== previous.user.id) throw unauthorized();
    return active;
  }

  async function request<T>(path: string, signal?: AbortSignal, method = "GET", body?: unknown) {
    const initial = await session(signal);
    if (!initial) throw unauthorized();
    const attempt = async (token: string) => {
      signal?.throwIfAborted();
      try {
        return await send(path, {
          method, signal, cache: "no-store", redirect: "error",
          headers: { Authorization: "Bearer " + token, ...(body === undefined ? {} : { "Content-Type": "application/json" }) },
          body: body === undefined ? undefined : JSON.stringify(body),
        });
      } catch {
        signal?.throwIfAborted();
        throw new ApiError("NETWORK_ERROR", 0, "Could not reach Twiggy. Check your connection and try again.");
      }
    };

    let response = await attempt(initial.access_token);
    // FastAPI rejects invalid bearers before performing protected operations.
    if (response.status === 401) response = await attempt((await renew(initial, signal)).access_token);
    if (response.status === 401) throw unauthorized();
    if (response.status === 204) return undefined as T;
    const payload = await response.json().catch(() => undefined);
    signal?.throwIfAborted();
    if (!response.ok) {
      const code = typeof payload?.code === "string" ? payload.code : "HTTP_ERROR";
      const message = typeof payload?.error === "string" ? payload.error :
        response.status >= 500 ? "Twiggy is temporarily unavailable. Try again." : "Twiggy could not complete the request.";
      throw new ApiError(code, response.status, message);
    }
    if (payload === undefined) throw new ApiError("INVALID_RESPONSE", response.status, "Twiggy returned an unreadable response.");
    return payload as T;
  }

  const thread = (id: string) => "/api/genie/conversations/" + encodeURIComponent(id);
  return {
    profile: (signal?: AbortSignal) => request<Profile | null>("/api/profile", signal),
    updateProfile: (body: ProfileUpdate, signal?: AbortSignal) => request<Profile>("/api/profile", signal, "PUT", body),
    cart: (signal?: AbortSignal) => request<Cart>("/api/cart", signal),
    updateCart: (change: CartChange, signal?: AbortSignal) => request<Cart>("/api/cart", signal, "PATCH", change),
    menu: (id: string, signal?: AbortSignal) =>
      request<Restaurant>("/api/restaurants/" + encodeURIComponent(id) + "/menu", signal),
    order: (id: string, signal?: AbortSignal) => request<OrderDetails>("/api/orders/" + encodeURIComponent(id), signal),
    conversations: (signal?: AbortSignal) => request<Conversation[]>("/api/genie/conversations", signal),
    messages: (id: string, after = 0, signal?: AbortSignal) =>
      request<ConversationMessage[]>(thread(id) + "/messages?after=" + after, signal),
    deleteConversation: (id: string, signal?: AbortSignal) => request<void>(thread(id), signal, "DELETE"),
    genie: (body: GeniePrompt, signal?: AbortSignal) => request<GenieResponse>("/api/genie", signal, "POST", body),
    action: (id: string, body: ActionControl, signal?: AbortSignal) =>
      request<GenieResponse>(thread(id) + "/actions", signal, "POST", body),
  };
}
