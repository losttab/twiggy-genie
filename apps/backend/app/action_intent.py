"""Conservative chat authorization and typed, non-executable model proposals."""

import re
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from .schemas.commerce import DishId, Limit, Quantity


class Proposal(BaseModel):
    model_config = ConfigDict(extra="forbid")


class AddProposal(Proposal):
    action: Literal["add_to_cart"]
    dishId: DishId
    quantity: Annotated[Quantity, Field(strict=True)] = 1
    spendingLimit: Annotated[Limit, Field(strict=True)] | None = None


class PreviewProposal(Proposal):
    action: Literal["preview_order"]
    spendingLimit: Annotated[Limit, Field(strict=True)] | None = None


class CancelProposal(Proposal):
    action: Literal["prepare_cancel"]
    orderId: UUID


ActionProposal = Annotated[AddProposal | PreviewProposal | CancelProposal, Field(discriminator="action")]

LEAD = r"(?:(?:please|(?:can|could|would) you) )?"
CEILING = r"(?:under|below|less than|up to|at most|no more than) (?:\u20b9|inr ?|rs\.? ?)\d[\d,]*(?:\.\d+)?"


def intent_kind(message: str):
    text = message.casefold()
    for pattern, schema in (
        (r"add\b", AddProposal),
        (r"(?:preview|show me (?:the |my )?(?:checkout|order preview))\b", PreviewProposal),
        (r"(?:cancel|prepare to cancel)\b", CancelProposal),
    ):
        if re.match(LEAD + pattern, text):
            return schema
    return None


def entities_from_results(results):
    for result in results:
        for row in result.get("restaurants", [result]):
            if row.get("id"):
                yield {"id": row["id"], "name": row.get("name")}
            for item in row.get("items", []):
                dish = item.get("id") or item.get("dishId") or item.get("dish_id")
                if dish:
                    yield {"id": dish, "name": item.get("name") or item.get("dish_name")}


def recent_entities(history):
    return next((row["entities"] for row in reversed(history)
                 if row["role"] == "assistant" and row.get("entities")), [])


def unclear_dish(message, history):
    text = message.casefold()
    if re.search(r"\bd[0-9]{4}\b", text):
        return False
    dishes = [row for row in recent_entities(history) if row["id"].startswith("D")]
    if re.fullmatch(LEAD + r"add (?:\w+ )?(?:it|that|that dish) to (?:my |the )?cart[.!?]*", text):
        return len({row["id"] for row in dishes}) != 1 or not dishes[0].get("complete")
    return any(row.get("name") and not row.get("uniqueName")
               and re.search(rf"(?<!\w){re.escape(row['name'].casefold())}(?![\w(])", text)
               for row in dishes)


def exact_action(message, history, price_cap):
    """Authorize only whole-message commands with unambiguous parameters."""
    text = message.casefold().strip().rstrip("?!").rstrip(".")
    cap = None
    ceiling = re.search(r" (" + CEILING + r")$", text)
    if ceiling:
        cap = price_cap(ceiling[1])
        if cap is None or cap < 1:
            return None
        text = text[:ceiling.start()]
    if re.fullmatch(LEAD + r"(?:preview (?:my |the )?(?:order|checkout)|show me (?:the |my )?order preview)", text):
        return PreviewProposal(action="preview_order", spendingLimit=cap)

    cancel = re.fullmatch(LEAD + r"(?:prepare to )?cancel (?:my |the )?order(?: ([0-9a-f-]{36}))?", text)
    if cancel and cap is None:
        ids = {entry["id"] for entry in recent_entities(history)
               if re.fullmatch(r"[0-9a-f-]{36}", entry["id"])}
        target = cancel[1] or (next(iter(ids)) if len(ids) == 1 else None)
        if target:
            try:
                return CancelProposal(action="prepare_cancel", orderId=UUID(target))
            except ValueError:
                return None

    match = re.fullmatch(LEAD + r"add (.+?)(?: to (?:my |the )?cart)", text)
    if not match:
        return None
    reference = match[1]
    quantity = 1
    words = ("one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten")
    first, sep, rest = reference.partition(" ")
    if sep and (first.isascii() and first.isdecimal() or first in words):
        if first.isdecimal() and len(first) > 3:
            return None
        quantity = int(first) if first.isdecimal() else words.index(first) + 1
        reference = rest
    if not 1 <= quantity <= 100:
        return None
    if re.fullmatch(r"d[0-9]{4}", reference):
        dish = reference.upper()
    else:
        pronoun = reference in {"it", "that", "that dish"}
        ids = {entry["id"] for entry in recent_entities(history)
               if re.fullmatch(r"D[0-9]{4}", entry["id"]) and
               ((pronoun and entry.get("complete")) or
                (entry.get("uniqueName") and (entry.get("name") or "").casefold() == reference))}
        if len(ids) != 1:
            return None
        dish = next(iter(ids))
    return AddProposal(action="add_to_cart", dishId=dish, quantity=quantity, spendingLimit=cap)
