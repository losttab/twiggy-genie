"use client";

import { useEffect, useState } from "react";
import { api } from "../../lib/auth";
import type {
  ActionProposal, Cart, CommerceResult, Order, OrderDetails, OrderPreview, PendingAction, Restaurant,
} from "../../lib/contracts";
import { actionError, makeApproval, money, type ActionInput } from "../../lib/workspace";
import { Button, Card, Dialog, ErrorState, Loading } from "./ui";

const diet = { veg: "Vegetarian", egg: "Contains egg", nonveg: "Non-vegetarian" };
const warnings: Record<string, string> = {
  ABOVE_DEFAULT_BUDGET: "Above your default budget.",
  HIGH_VALUE: "This order requires a separate high-value acknowledgement.",
};

export function CartSummary({ cart, preview = false }: { cart: Cart; preview?: boolean }) {
  return <>
    <ul className="cart-items">
      {cart.items.map(item => <li key={item.dishId}>
        <span><strong>{item.name}</strong><small>{item.quantity} &times; {money.format(item.unitPrice)}</small></span>
        <strong>{money.format(item.subtotal)}</strong>
      </li>)}
    </ul>
    <div className="cart-total"><span>{preview ? "Total to approve" : "Cart total"}</span><strong>{money.format(cart.total)}</strong></div>
    {preview && <p className="muted text-sm">The preview does not provide a separate fee breakdown.</p>}
    {cart.items.length > 0 && <p className="muted text-sm">Estimated delivery: {cart.etaMinutes} min</p>}
    {cart.spendingLimit !== null && <p className="muted text-sm">Spending limit: {money.format(cart.spendingLimit)}</p>}
    {cart.warnings.map(warning => <p key={warning} className="notice">{Object.hasOwn(warnings, warning) ? warnings[warning] : warning}</p>)}
  </>;
}

function RestaurantCard({ restaurant, add, menu, disabled }: {
  restaurant: Restaurant; add: (id: string) => void; menu?: (id: string) => void; disabled: boolean;
}) {
  return <Card className="commerce-card">
    <div className="flex flex-wrap items-start justify-between gap-2">
      <div><h3 className="font-semibold">{restaurant.name}</h3>
        <p className="muted text-sm">{restaurant.cuisine} &middot; {restaurant.city} &middot; {restaurant.is_open ? "Open" : "Closed"}</p>
        {restaurant.etaMinutes !== null &&
          <p className="muted text-sm">Fastest delivery: {restaurant.etaMinutes} min &middot; Travel: {restaurant.travelMinutes} min</p>}
      </div>
      {menu && <Button type="button" onClick={() => menu(restaurant.id)}>View menu</Button>}
    </div>
    {!restaurant.items.length && <p className="muted text-sm">No compatible dishes in this result.</p>}
    <ul className="dish-list">
      {restaurant.items.map(dish => <li key={dish.id}>
        <div>
          <strong>{dish.name}</strong>
          <p className="muted text-sm">{diet[dish.veg_type]}{dish.jain_friendly && " / Jain-friendly"} &middot; {dish.id}</p>
          {dish.allergens.length > 0 && <p className="muted text-sm">Listed allergens: {dish.allergens.join(", ")}</p>}
          <p className="muted text-sm">{money.format(dish.price)} &middot; Est. {dish.etaMinutes} min</p>
        </div>
        <Button type="button" disabled={disabled || !restaurant.is_open} onClick={() => add(dish.id)}
          aria-label={`Add ${dish.name} (${dish.id}) to cart`}>Add</Button>
      </li>)}
    </ul>
  </Card>;
}

function OrderSummary({ order }: { order: Order | OrderDetails }) {
  return <div className="grid gap-1 text-sm">
    <strong>{order.status.replaceAll("_", " ")} &middot; {money.format(order.total)}</strong>
    <p className="muted break-all">Order {order.id}</p>
    <p className="muted">Delivery estimate at placement: {order.eta_minutes} min</p>
    {"items" in order && order.items.map(item => <p key={item.dish_id}>{item.quantity} &times; {item.dish_name}</p>)}
  </div>;
}

export function Results({ results, add, menu, track, disabled }: {
  results: CommerceResult[]; add: (id: string) => void; menu: (id: string) => void;
  track: (id: string) => void; disabled: boolean;
}) {
  return <div className="result-stack">
    {results.map((result, index) => {
      if ("restaurants" in result) return <div key={index} className="result-stack">
        {!result.restaurants.length && <p className="muted text-sm">No matching restaurants.</p>}
        {result.restaurants.slice(0, 5).map(restaurant => <RestaurantCard key={restaurant.id}
          restaurant={{ ...restaurant, items: restaurant.items.slice(0, 3) }} add={add} menu={menu} disabled={disabled} />)}
        {result.restaurants.length > 5 && <p className="muted text-sm">Showing the first five recommendations.</p>}
      </div>;
      if ("cuisine" in result) return <RestaurantCard key={index} restaurant={result} add={add} disabled={disabled} />;
      if ("status" in result) return <Card className="commerce-card" key={index}>
        <OrderSummary order={result} />
        <Button type="button" onClick={() => track(result.id)}>Track order</Button>
      </Card>;
      return <Card className="commerce-card" key={index}>
        <h3 className="font-semibold">{"confirmationId" in result ? "Order preview" : "Cart snapshot"}</h3>
        <CartSummary cart={result} preview={"confirmationId" in result} />
      </Card>;
    })}
  </div>;
}

export function Proposal({ proposal, apply, disabled }: { proposal: ActionProposal; apply: () => void; disabled: boolean }) {
  const label = proposal.action === "add_to_cart" || proposal.action === "add_and_preview"
    ? `Add ${proposal.quantity ?? 1} × ${proposal.dishId}${proposal.action === "add_and_preview" ? " and preview checkout" : ""}`
    : proposal.action === "set_quantity" ? `Set ${proposal.dishId} quantity to ${proposal.quantity}` :
    proposal.action === "prepare_cancel" ? `Prepare cancellation for order ${proposal.orderId}` : "Preview checkout";
  return <Card className="commerce-card">
    <h3 className="font-semibold">Suggested action</h3><p>{label}</p>
    {"spendingLimit" in proposal && proposal.spendingLimit != null && <p>Limit: {money.format(proposal.spendingLimit)}</p>}
    <Button type="button" onClick={apply} disabled={disabled}>Apply suggestion</Button>
  </Card>;
}

function useDetails<T>(id: string, read: (id: string, signal: AbortSignal) => Promise<T>) {
  const [data, setData] = useState<T>();
  const [error, setError] = useState("");
  const [refresh, setRefresh] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    read(id, controller.signal).then(value => {
      if (!controller.signal.aborted) setData(value);
    }).catch(err => { if (!controller.signal.aborted) setError(actionError(err)); });
    return () => controller.abort();
  }, [id, read, refresh]);
  return { data, error, retry: () => { setData(undefined); setError(""); setRefresh(value => value + 1); } };
}

export function MenuDialog({ id, close, add, disabled }: {
  id: string; close: () => void; add: (id: string) => void; disabled: boolean;
}) {
  const menu = useDetails(id, api.menu);
  return <Dialog title="Restaurant menu" close={close}>
    {menu.error ? <ErrorState retry={menu.retry}>{menu.error}</ErrorState> : menu.data ?
      <RestaurantCard restaurant={menu.data} add={add} disabled={disabled} /> : <Loading>Loading menu</Loading>}
  </Dialog>;
}

export function TrackDialog({ id, close, cancel, disabled }: {
  id: string; close: () => void; cancel: (id: string) => void; disabled: boolean;
}) {
  const order = useDetails(id, api.order);
  return <Dialog title="Track order" close={close}>
    {order.error ? <ErrorState retry={order.retry}>{order.error}</ErrorState> : order.data ? <>
      <OrderSummary order={order.data} />
      <div className="flex flex-wrap gap-2">
        <Button type="button" onClick={order.retry}>Refresh status</Button>
        {(order.data.status === "PLACED" || order.data.status === "ACCEPTED") &&
          <Button type="button" onClick={() => cancel(id)} disabled={disabled}>Review cancellation</Button>}
      </div>
    </> : <Loading>Loading status</Loading>}
  </Dialog>;
}

export function ConfirmDialog({ pending, preview, close, confirm }: {
  pending: PendingAction; preview?: OrderPreview; close: () => void; confirm: (input: ActionInput) => void;
}) {
  const [highValue, setHighValue] = useState(false);
  const [budget, setBudget] = useState(false);
  const [now, setNow] = useState(() => Date.now());
  const expires = Date.parse(pending.expiresAt);
  useEffect(() => {
    const timer = window.setTimeout(() => setNow(Date.now()), Math.max(0, expires - Date.now()) + 10);
    return () => window.clearTimeout(timer);
  }, [expires]);
  const validPreview = pending.action === "confirm_cancel" ||
    (preview?.confirmationId === pending.confirmationId && preview.total === pending.approvedTotal);
  const approval = validPreview ? makeApproval(pending, highValue, budget, now) : null;
  return <Dialog title={pending.action === "confirm_order" ? "Review order" : "Confirm cancellation"} close={close}>
    {pending.action === "confirm_order" ? <>
      {preview && <CartSummary cart={preview} preview />}
      {pending.requiresHighValueAcknowledgement && <label className="consent">
        <input type="checkbox" checked={highValue} onChange={event => setHighValue(event.target.checked)} />
        I acknowledge the high-value total of {money.format(pending.approvedTotal)}.
      </label>}
      {pending.requiresBudgetOverrunConsent && <label className="consent">
        <input type="checkbox" checked={budget} onChange={event => setBudget(event.target.checked)} />
        I agree to go over my default budget.
      </label>}
    </> : <p className="break-all">Cancel order {pending.orderId}?</p>}
    {now >= expires && <p role="status" className="notice">This confirmation has expired. Request a fresh preview.</p>}
    {!validPreview && <p className="notice">The preview is unavailable. Request a fresh preview.</p>}
    <Button type="button" variant="primary" disabled={!approval} onClick={() => {
      const current = validPreview && makeApproval(pending, highValue, budget);
      if (current) confirm(current);
      else setNow(Date.now());
    }}>
      {pending.action === "confirm_order" ? `Place order for ${money.format(pending.approvedTotal)}` : "Cancel this order"}
    </Button>
  </Dialog>;
}
