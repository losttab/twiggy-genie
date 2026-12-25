"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { ApiError } from "../../lib/api";
import { api, auth, useSession } from "../../lib/auth";
import type { Cart, CartChange, Conversation, OrderPreview, Profile } from "../../lib/contracts";
import { Button, Card, Dialog, ErrorState, Loading } from "./ui";
import { ThemeControl } from "./theme-control";
import { ConfirmDialog, MenuDialog, Proposal, Results, TrackDialog } from "./commerce";
import { useGenie } from "./use-genie";
import { money } from "../../lib/workspace";

const prompts = [
  { icon: "\u2726", title: "Find something comforting", detail: "South Indian favourites", prompt: "Find comforting South Indian food near me." },
  { icon: "\u20b9", title: "Stay within budget", detail: "Vegetarian meals under Rs. 300", prompt: "Find vegetarian meals under \u20b9300." },
  { icon: "\u23f1", title: "Get it here fast", detail: "Options with a shorter delivery ETA", prompt: "Find restaurants with the fastest delivery." },
  { icon: "\u25c8", title: "Order around my needs", detail: "Diet and allergen preferences", prompt: "Find meals that fit my diet and allergen preferences." },
];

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

function HistoryList({ signedIn, resource, open, selected, disabled }: {
  signedIn: boolean; resource: Resource<Conversation[]>; open: (thread: Conversation) => void;
  selected: string | null; disabled: boolean;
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
      <Button variant="quiet" disabled={disabled} aria-current={selected === thread.conversationId ? "true" : undefined}
        onClick={() => open(thread)}>
        <span>Conversation from {date.format(new Date(thread.updatedAt))}</span>
        <small>{thread.turns} {thread.turns === 1 ? "turn" : "turns"}</small>
      </Button>
    </li>)}
  </ul>;
}

function CartContents({ signedIn, resource, disabled, edit, preview }: {
  signedIn: boolean; resource: Resource<Cart>; disabled: boolean;
  edit: (change: CartChange) => void; preview: () => void;
}) {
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
        <div><strong>{item.name}</strong><small>{money.format(item.unitPrice)} each</small>
          <div className="quantity-controls">
            <Button variant="quiet" disabled={disabled || item.quantity <= 1} aria-label={`Decrease quantity of ${item.name}`}
              onClick={() => edit({ action: "update", dishId: item.dishId, quantity: item.quantity - 1 })}>&minus;</Button>
            <span aria-label="Quantity">{item.quantity}</span>
            <Button variant="quiet" disabled={disabled || item.quantity >= 100} aria-label={`Increase quantity of ${item.name}`}
              onClick={() => edit({ action: "update", dishId: item.dishId, quantity: item.quantity + 1 })}>+</Button>
          </div>
          <Button variant="quiet" disabled={disabled} onClick={() => edit({ action: "remove", dishId: item.dishId })}
            aria-label={`Remove ${item.name}`}>Remove</Button>
        </div>
        <strong>{money.format(item.subtotal)}</strong>
      </li>)}
    </ul>
    {cart.warnings.length > 0 && <p className="muted text-sm">This cart has checkout warnings to review.</p>}
    <div className="cart-total"><span>Cart total</span><strong>{money.format(cart.total)}</strong></div>
    <p className="muted text-sm">Est. delivery: {cart.etaMinutes} min</p>
    <Button className="mt-3 w-full" variant="primary" disabled={disabled} onClick={preview}>Preview checkout</Button>
  </>;
}

export function Workspace() {
  const account = useSession();
  const owner = account.status === "ready" ? account.session?.user.id : undefined;
  return <Shell key={owner ?? "guest"} owner={owner} authState={account.status} />;
}

function Shell({ owner, authState }: { owner?: string; authState: ReturnType<typeof useSession>["status"] }) {
  const signedIn = Boolean(owner);
  const profile: Resource<Profile | null> = useResource(api.profile, signedIn);
  const conversations = useResource(api.conversations, signedIn);
  const cart = useResource(api.cart, signedIn);
  const [draft, setDraft] = useState("");
  const [drawer, setDrawer] = useState<"left" | "right">();
  const genie = useGenie(owner, conversations.data, () => { cart.retry(); conversations.retry(); });
  const [menu, setMenu] = useState<string>();
  const [order, setOrder] = useState<string>();
  const [review, setReview] = useState(false);
  const latest = genie.messages?.at(-1)?.response;
  const pending = latest?.pendingAction;
  const preview = latest?.results.find((result): result is OrderPreview => "confirmationId" in result);
  const canReview = pending && pending.pendingId !== genie.invalidated && genie.ready;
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
    genie.select(null);
    setDraft("");
    setReview(false);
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

  function add(dish: string) {
    if (genie.send(`Add ${dish} to my cart`)) setMenu(undefined);
  }

  const cartPanel = authState === "loading" ? <Loading>Restoring session</Loading> :
    <CartContents signedIn={signedIn} resource={cart} disabled={!genie.ready} edit={genie.editCart}
      preview={() => { if (genie.send("Preview my order")) setDrawer(undefined); }} />;

  const navigationLocked = Boolean(genie.busy || genie.failure?.retry);
  const sidebar = <>
    <Button variant="primary" className="new-chat" disabled={navigationLocked} onClick={newDraft}><span aria-hidden="true">+</span> New chat</Button>
    <p className="section-label">CONVERSATIONS</p>
    {authState === "loading" ? <Loading>Restoring session</Loading> : <HistoryList
      signedIn={signedIn} resource={conversations}
      selected={genie.view.id} disabled={navigationLocked}
      open={thread => { genie.select(thread.conversationId, thread.turns); setDraft(""); setDrawer(undefined); setReview(false); }}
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
        {!genie.view.id && !genie.busy && !genie.failure && <>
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
        </>}
        {(genie.view.id || genie.busy || genie.failure) && <section aria-label="Conversation" className="conversation">
          {genie.view.after > 0 && <Button type="button" disabled={Boolean(genie.busy)} onClick={genie.earlier}>Load earlier messages</Button>}
          {genie.historyError && <ErrorState retry={genie.refreshHistory}>{genie.historyError}</ErrorState>}
          {genie.view.id && !genie.messages && !genie.historyError && <Loading>Loading conversation</Loading>}
          <ol className="conversation-messages">
            {genie.messages?.map(message => <li key={message.position} className={`message message-${message.role}`}>
              <strong>{message.role === "assistant" ? "Genie" : "You"}</strong>
              {message.response?.results.length && message.content.length > 450
                ? <details className="genie-reply">
                  <summary>Read Genie&apos;s full reply</summary>
                  <p className="message-copy">{message.content}</p>
                </details>
                : <p className="message-copy">{message.content}</p>}
              {message.response?.toolsUsed.length ? <p className="muted text-xs">
                Tools: {message.response.toolsUsed.join(", ")}
              </p> : null}
              {message.response && <Results results={message.response.results} add={add}
                menu={setMenu} track={setOrder} disabled={!genie.ready} />}
            </li>)}
          </ol>
          {genie.received && !genie.messages && <div className="message">
            <strong>Genie</strong><p className="message-copy">{genie.received.reply}</p>
            <Results results={genie.received.results} add={add} menu={setMenu} track={setOrder} disabled />
          </div>}
          {latest?.actionProposal && <Proposal proposal={latest.actionProposal} disabled={!genie.ready}
            apply={() => { if (latest.actionProposal) genie.action(latest.actionProposal); }} />}
          {canReview && <Button type="button" variant="primary" onClick={() => setReview(true)}>
            {pending.action === "confirm_order" ? "Review and confirm order" : "Review and confirm cancellation"}
          </Button>}
          {genie.runningPrompt && <p className="message message-user message-copy">{genie.runningPrompt}</p>}
          {genie.busy && <Loading>{genie.busy === "chat" ? "Genie is working" : "Saving your update"}</Loading>}
          {genie.failure && <div className="grid gap-2">
            <ErrorState retry={genie.failure.retry ? genie.retry : undefined}>{genie.failure.message}</ErrorState>
            {genie.failure.retry && <Button type="button" variant="quiet" onClick={genie.dismissFailure}>Dismiss and refresh</Button>}
            {genie.failure.draft && <Button type="button" variant="quiet" onClick={() => {
              setDraft(genie.failure?.draft ?? ""); composer.current?.focus();
            }}>Edit message</Button>}
          </div>}
        </section>}
        <section className={genie.view.id ? "composer-section composer-in-thread" : "composer-section"} aria-label="Message Genie">
          <Card className="composer">
            <form onSubmit={event => {
              event.preventDefault();
              if (genie.send(draft)) setDraft("");
            }}>
              <label className="sr-only" htmlFor="draft">Message for Genie</label>
              <textarea id="draft" ref={composer} value={draft} rows={2} maxLength={2000}
                onChange={event => setDraft(event.target.value)} placeholder="What are you craving?" aria-describedby="draft-status" />
              <div className="composer-footer">
                <span id="draft-status">{signedIn ? "Genie can make mistakes. Review before ordering." :
                  <Link className="account-link" href="/login">Log in to send a message</Link>}</span>
                {genie.busy === "chat"
                  ? <Button type="button" onClick={genie.stop}>Stop waiting</Button>
                  : <Button type="submit" variant="primary" disabled={!genie.ready || !draft.trim()} aria-label="Send message">&#8593;</Button>}
              </div>
            </form>
          </Card>
        </section>
      </main>
    </div>

    <aside className="cart-rail desktop-rail" aria-labelledby="cart-heading">
      <div className="cart-heading"><h2 id="cart-heading">Your cart</h2>
        {itemCount !== undefined && <span className="count">{itemCount}</span>}
      </div>
      {cartPanel}
    </aside>
    {drawer === "left" && <Dialog title="Conversations" drawer="left" close={() => setDrawer(undefined)}>{sidebar}</Dialog>}
    {drawer === "right" && <Dialog title="Your cart" drawer="right" close={() => setDrawer(undefined)}>
      {cartPanel}
      {genie.failure && <ErrorState>{genie.failure.message}</ErrorState>}
    </Dialog>}
    {menu && <MenuDialog key={menu} id={menu} close={() => setMenu(undefined)} add={add} disabled={!genie.ready} />}
    {order && <TrackDialog key={order} id={order} close={() => setOrder(undefined)} disabled={!genie.ready}
      cancel={id => { if (genie.send(`Cancel order ${id}`)) setOrder(undefined); }} />}
    {review && canReview && <ConfirmDialog key={pending.pendingId} pending={pending} preview={preview}
      close={() => setReview(false)} confirm={input => { setReview(false); genie.action(input); }} />}
  </div>;
}
