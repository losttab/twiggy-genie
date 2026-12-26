import { ApiError } from "./api";
import type { ActionControl, ConversationMessage, PendingAction } from "./contracts";

type WithoutRequest<T> = T extends ActionControl ? Omit<T, "expectedRevision" | "requestId"> : never;
export type ActionInput = WithoutRequest<ActionControl>;

export const money = new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", maximumFractionDigits: 0 });

export const historyPageSize = 50;
export function recentCursor(turns: number) {
  return Math.max(0, 2 * turns - historyPageSize);
}

export function mergeHistory(existing: ConversationMessage[], incoming: ConversationMessage[]) {
  const positions = new Map(existing.map(item => [item.position, item]));
  for (const item of incoming) positions.set(item.position, item);
  return [...positions.values()].sort((left, right) => left.position - right.position);
}

export function makeApproval(pending: PendingAction, highValue: boolean, budget: boolean, now = Date.now()): ActionInput | null {
  const expires = Date.parse(pending.expiresAt);
  if (!Number.isFinite(expires) || expires <= now ||
      (pending.requiresHighValueAcknowledgement && !highValue) ||
      (pending.requiresBudgetOverrunConsent && !budget)) return null;
  if (pending.action === "confirm_cancel") return { action: "confirm_cancel", pendingId: pending.pendingId, approved: true };
  return {
    action: "confirm_order", pendingId: pending.pendingId, approved: true, approvedTotal: pending.approvedTotal,
    acknowledgeHighValue: highValue, acceptBudgetOverrun: budget,
  };
}

export const refreshPreview = new Set([
  "CONFIRMATION_EXPIRED", "STALE_CONFIRMATION", "CONFIRMATION_USED", "TOTAL_MISMATCH", "INVALID_PENDING_ACTION",
]);

export function actionError(error: unknown) {
  if (!(error instanceof ApiError)) return "The request could not be completed.";
  if (refreshPreview.has(error.code)) return "This confirmation is no longer valid. Review a fresh preview before confirming.";
  const messages: Record<string, string> = {
    CONVERSATION_CHANGED: "This conversation changed. Review its latest messages before trying again.",
    CART_CHANGED: "The cart changed. Review the current cart before changing the quantity.",
    AGENT_RATE_LIMITED: "Genie is receiving too many requests. Wait a moment before trying again.",
    AGENT_PROVIDER_REJECTED: "Genie could not complete that request with the provider.",
    DIET_CONFLICT: "An item conflicts with your dietary preferences.",
    ALLERGEN_CONFLICT: "An item conflicts with your allergen preferences.",
    SPENDING_LIMIT: "The cart exceeds its spending limit.",
    MULTIPLE_RESTAURANTS: "Your cart can contain items from one restaurant at a time.",
    CART_EMPTY: "Add an item to the cart before requesting a preview.",
    CANCELLATION_CLOSED: "This order is no longer eligible for cancellation.",
    HIGH_VALUE_CONFIRMATION_REQUIRED: "Review the high-value total before confirming.",
    BUDGET_ACK_REQUIRED: "Review the budget overrun before confirming.",
    RESTAURANT_CLOSED: "This restaurant is closed.",
  };
  return Object.hasOwn(messages, error.code) ? messages[error.code] : error.message;
}
