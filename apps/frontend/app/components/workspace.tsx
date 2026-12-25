"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { ApiError } from "../../lib/api";
import { api, auth, useSession } from "../../lib/auth";
import type { Cart, Conversation, ConversationMessage, Profile } from "../../lib/contracts";
import { Button, Card, Dialog, ErrorState, Loading } from "./ui";
import { ThemeControl } from "./theme-control";

const prompts = [
  { icon: "\u2726", title: "Find something comforting", detail: "South Indian favourites", prompt: "Find comforting South Indian food near me." },
  { icon: "\u20b9", title: "Stay within budget", detail: "Vegetarian meals under Rs. 300", prompt: "Find vegetarian meals under \u20b9300." },
  { icon: "\u23f1", title: "Get it here fast", detail: "Options with a shorter delivery ETA", prompt: "Find restaurants with the fastest delivery." },
  { icon: "\u25c8", title: "Order around my needs", detail: "Diet and allergen preferences", prompt: "Find meals that fit my diet and allergen preferences." },
];

const money = new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", maximumFractionDigits: 0 });
const date = new Intl.DateTimeFormat("en-IN", { day: "numeric", month: "short", year: "numeric" });

type Resource<T> = { data?: T; error?: string; retry: () => void };

function useResource<T>(fetcher: (signal: AbortSignal) => Promise<T>, enabled: boolean): Resource<T> {
  const [state, setState] = useState<Omit<Resource<T>, "retry">>({});
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    if (!enabled) return;
    const controller = new AbortController();
    fetcher(controller.signal).then(data => {
      if (!controller.signal.aborted) setState({ data });
    }).catch(error => {
      if (!controller.signal.aborted) setState({ error: error instanceof ApiError ? error.message : "Unable to load. Try again." });
    });
    return () => controller.abort();
  }, [fetcher, enabled, attempt]);
  return { ...state, retry: () => { setState({}); setAttempt(value => value + 1); } };
}

export function Brand() {
  return <Link className="brand" href="/">
    <span className="brand-mark" aria-hidden="true">&#10022;</span>
    <span><strong>Twiggy <em>Genie</em></strong><small>YOUR FOOD ASSISTANT</small></span>
  </Link>;
}

function HistoryList({ signedIn, resource, open }: {
  signedIn: boolean; resource: Resource<Conversation[]>; open: (id: string) => void;
}) {
  if (!signedIn) return <div className="rail-empty">
    <strong>Your chats belong here</strong>
    <p>Log in to access your saved conversations.</p>
  </div>;
  if (resource.error) return <ErrorState retry={resource.retry}>{resource.error}</ErrorState>;
  if (!resource.data) return <Loading>Loading conversations</Loading>;
  if (!resource.data.length) return <div className="rail-empty">
    <strong>No conversations yet</strong>
    <p>Saved conversations will appear here.</p>
  </div>;
  return <ul className="history-list">
    {resource.data.map(thread => <li key={thread.conversationId}>
      <Button variant="quiet" onClick={() => open(thread.conversationId)}>
        <span>Conversation from {date.format(new Date(thread.updatedAt))}</span>
        <small>{thread.turns} {thread.turns === 1 ? "turn" : "turns"}</small>
      </Button>
    </li>)}
  </ul>;
}

function HistoryDialog({ id, close }: { id: string; close: () => void }) {
  const [messages, setMessages] = useState<ConversationMessage[]>();
  const [error, setError] = useState("");
  const [pending, setPending] = useState(true);
  const [cursor, setCursor] = useState(0);
  const [attempt, setAttempt] = useState(0);
  const [more, setMore] = useState(false);
  useEffect(() => {
    const controller = new AbortController();
    api.messages(id, cursor, controller.signal).then(page => {
      if (!controller.signal.aborted) {
        setMessages(previous => cursor ? [...(previous ?? []), ...page] : page);
        setMore(page.length === 50);
      }
    }).catch(error => {
      if (!controller.signal.aborted) setError(error instanceof ApiError ? error.message : "Unable to load history.");
    }).finally(() => { if (!controller.signal.aborted) setPending(false); });
    return () => controller.abort();
  }, [cursor, id, attempt]);
  return <Dialog title="Conversation history" close={close}>
    <p className="muted text-sm">Read-only history</p>
    {messages?.length ? <ol className="history-messages">
      {messages.map(message => <li key={message.position}>
        <strong>{message.role === "assistant" ? "Genie" : "You"}</strong>
        <p>{message.content}</p>
      </li>)}
    </ol> : messages && <p className="muted">This conversation has no messages.</p>}
    {pending && <Loading>Loading messages</Loading>}
    {error && <ErrorState retry={() => { setError(""); setPending(true); setAttempt(value => value + 1); }}>{error}</ErrorState>}
    {more && !pending && !error && <Button onClick={() => {
      const last = messages?.at(-1)?.position;
      if (last !== undefined) { setPending(true); setCursor(last); }
    }}>Load more</Button>}
  </Dialog>;
}

function CartContents({ signedIn, resource }: { signedIn: boolean; resource: Resource<Cart> }) {
  if (resource.error) return <ErrorState retry={resource.retry}>{resource.error}</ErrorState>;
  if (signedIn && !resource.data) return <Loading>Loading cart</Loading>;
  if (!resource.data?.items.length) return <Card className="cart-empty">
    <span className="cart-illustration" aria-hidden="true"><span /></span>
    <strong>{signedIn ? "Your cart is empty" : "Your cart is waiting"}</strong>
    <p>{signedIn ? "Items in your account will show up here." : "Log in to see items from your account."}</p>
    {!signedIn && <Link className="button button-secondary" href="/login">Log in</Link>}
  </Card>;
  const cart = resource.data;
  return <>
    <ul className="cart-items">
      {cart.items.map(item => <li key={item.dishId}>
        <span><strong>{item.name}</strong><small>{item.quantity} &times; {money.format(item.unitPrice)}</small></span>
        <strong>{money.format(item.subtotal)}</strong>
      </li>)}
    </ul>
    {cart.warnings.length > 0 && <p className="muted text-sm">This cart has checkout warnings to review.</p>}
    <div className="cart-total"><span>Subtotal</span><strong>{money.format(cart.total)}</strong></div>
    <p className="muted text-sm">Cart is read-only in this preview.</p>
  </>;
}

export function Workspace() {
  const account = useSession();
  const owner = account.status === "ready" ? account.session?.user.id : undefined;
  return <Shell key={owner ?? "guest"} signedIn={Boolean(owner)} authState={account.status} />;
}

function Shell({ signedIn, authState }: { signedIn: boolean; authState: ReturnType<typeof useSession>["status"] }) {
  const profile: Resource<Profile | null> = useResource(api.profile, signedIn);
  const conversations = useResource(api.conversations, signedIn);
  const cart = useResource(api.cart, signedIn);
  const [draft, setDraft] = useState("");
  const [drawer, setDrawer] = useState<"left" | "right">();
  const [history, setHistory] = useState<string>();
  const [logoutError, setLogoutError] = useState("");
  const [signingOut, setSigningOut] = useState(false);
  const composer = useRef<HTMLTextAreaElement>(null);
  const focusDraft = useRef(false);
  const itemCount = cart.data?.items.reduce((count, item) => count + item.quantity, 0);

  useEffect(() => {
    const desktop = matchMedia("(min-width: 1024px)");
    const closeOnDesktop = () => { if (desktop.matches) setDrawer(undefined); };
    desktop.addEventListener("change", closeOnDesktop);
    return () => desktop.removeEventListener("change", closeOnDesktop);
  }, []);
  useEffect(() => {
    if (!drawer && focusDraft.current) { focusDraft.current = false; composer.current?.focus(); }
  }, [drawer]);

  function newDraft() {
    setDraft("");
    if (drawer) { focusDraft.current = true; setDrawer(undefined); }
    else composer.current?.focus();
  }

  async function logout() {
    setSigningOut(true);
    setLogoutError("");
    try {
      const { error } = await auth().signOut({ scope: "local" });
      if (error) throw error;
    } catch { setLogoutError("Could not log out. Try again."); }
    finally { setSigningOut(false); }
  }

  const sidebar = <>
    <Button variant="primary" className="new-chat" onClick={newDraft}><span aria-hidden="true">+</span> New chat</Button>
    <p className="section-label">CONVERSATIONS</p>
    {authState === "loading" ? <Loading>Restoring session</Loading> : <HistoryList
      signedIn={signedIn} resource={conversations}
      open={id => { setDrawer(undefined); setHistory(id); }}
    />}
  </>;

  const city = profile.data?.city ?? (signedIn ? (profile.error ? "City unavailable" : profile.data === null ? "Set your city" : "Loading city") : "City not set");

  return <div className="workspace">
    <a className="skip-link" href="#genie-main">Skip to workspace</a>
    <aside className="sidebar desktop-rail" aria-label="Conversations">
      <Brand />
      <div className="rail-content">{sidebar}</div>
    </aside>

    <div className="main-column">
      <header className="topbar">
        <div className="mobile-brand">
          <Button variant="quiet" aria-label="Open conversations" aria-haspopup="dialog" onClick={() => setDrawer("left")}>&#9776;</Button>
          <Brand />
        </div>
        <div className="location">
          <span className="location-dot" aria-hidden="true" />
          {city}
        </div>
        <nav className="top-actions" aria-label="Account and appearance">
          <ThemeControl />
          {authState === "loading" ? <span className="sr-only" role="status">Restoring session</span> :
            signedIn ? <>
              <Link href="/profile" className="button button-secondary">Profile</Link>
              <Button variant="quiet" onClick={logout} disabled={signingOut}>{signingOut ? "Logging out" : "Log out"}</Button>
            </> : <Link href="/login" className="button button-secondary">Log in</Link>}
          <Button variant="secondary" className="mobile-cart" aria-haspopup="dialog" onClick={() => setDrawer("right")}>
            Cart{itemCount ? ` (${itemCount})` : ""}
          </Button>
        </nav>
      </header>

      <main className="genie-main" id="genie-main" tabIndex={-1}>
        <div className="mobile-location"><span className="location-dot" aria-hidden="true" />{city}</div>
        {logoutError && <ErrorState>{logoutError}</ErrorState>}
        {profile.error && signedIn && <ErrorState retry={profile.retry}>{profile.error}</ErrorState>}
        {authState === "unavailable" && <p className="notice" role="status">Account access is unavailable in this environment.</p>}
        {signedIn && profile.data === null && <p className="notice">Add a city and food preferences in <Link href="/profile">your profile</Link>.</p>}
        <section className="welcome" aria-labelledby="welcome-title">
          <div className="hero-mark" aria-hidden="true"><span>&#10022;</span><i>&#10023;</i></div>
          <h1 id="welcome-title">Good food.<br className="hero-break" /> <em>Less thinking.</em></h1>
          <p>Tell Genie what you&apos;re craving, what to avoid, and how much you&apos;d like to spend.</p>
        </section>
        <section className="suggestions" aria-labelledby="suggestions-title">
          <h2 id="suggestions-title" className="section-label">SUGGESTED PROMPTS</h2>
          <div className="grid grid-cols-1 min-[560px]:grid-cols-2 gap-2.5">
            {prompts.map(prompt => <button type="button" className="prompt-card" key={prompt.title}
              onClick={() => { setDraft(prompt.prompt); composer.current?.focus(); }}>
              <span className="prompt-icon" aria-hidden="true" >{prompt.icon}</span>
              <span className="prompt-copy"><strong>{prompt.title}</strong><small>{prompt.detail}</small></span>
              <span className="prompt-arrow" aria-hidden="true">&#8599;</span>
            </button>)}
          </div>
        </section>
        <section className="composer-section" aria-label="Message draft">
          <Card className="composer">
            <label className="sr-only" htmlFor="draft">Draft a message for Genie</label>
            <textarea id="draft" ref={composer} value={draft} rows={2} maxLength={2000}
              onChange={event => setDraft(event.target.value)} placeholder="What are you craving?" aria-describedby="draft-status" />
            <div className="composer-footer">
              <span id="draft-status">Draft only &middot; Sending is coming later</span>
              <Button variant="primary" disabled aria-label="Send message (not available)">&#8593;</Button>
            </div>
          </Card>
        </section>
      </main>
    </div>

    <aside className="cart-rail desktop-rail" aria-labelledby="cart-heading">
      <div className="cart-heading"><h2 id="cart-heading">Your cart</h2>
        {itemCount !== undefined && <span className="count">{itemCount}</span>}
      </div>
      {authState === "loading" ? <Loading>Restoring session</Loading> : <CartContents signedIn={signedIn} resource={cart} />}
    </aside>
    {drawer === "left" && <Dialog title="Conversations" drawer="left" close={() => setDrawer(undefined)}>{sidebar}</Dialog>}
    {drawer === "right" && <Dialog title="Your cart" drawer="right" close={() => setDrawer(undefined)}>
      {authState === "loading" ? <Loading>Restoring session</Loading> : <CartContents signedIn={signedIn} resource={cart} />}
    </Dialog>}
    {history && <HistoryDialog key={history} id={history} close={() => setHistory(undefined)} />}
  </div>;
}
