"""Conservative chat authorization and typed, non-executable model proposals."""

import re
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from .schemas.commerce import DishId, Limit, Quantity
from .conversation_food import TERMS


class Proposal(BaseModel):
    model_config = ConfigDict(extra="forbid")


class AddProposal(Proposal):
    action: Literal["add_to_cart"]
    dishId: DishId
    quantity: Annotated[Quantity, Field(strict=True)] = 1
    spendingLimit: Annotated[Limit, Field(strict=True)] | None = None


class OrderProposal(AddProposal):
    action: Literal["add_and_preview"]


class QuantityProposal(Proposal):
    action: Literal["set_quantity"]
    dishId: DishId
    quantity: Annotated[Quantity, Field(strict=True)]


class PreviewProposal(Proposal):
    action: Literal["preview_order"]
    spendingLimit: Annotated[Limit, Field(strict=True)] | None = None


class CancelProposal(Proposal):
    action: Literal["prepare_cancel"]
    orderId: UUID


ActionProposal = Annotated[AddProposal | OrderProposal | QuantityProposal | PreviewProposal | CancelProposal,
                           Field(discriminator="action")]

LEAD = r"(?:(?:please|(?:can|could|would) you) )?"
CEILING = r"(?:under|below|less than|up to|at most|no more than) (?:(?:\u20b9|inr ?|rs\.? ?)\d[\d,]*(?:\.\d+)?|\d[\d,]*)"
QUANTITY_WORDS = {word: n for n, word in enumerate(
    "one two three four five six seven eight nine ten".split(), 1)}
BUDGET_DECLARATION = (r"(?:my |our |the )?(?:total )?budget"
                      r"(?:,?\s*(?:including|inclusive of|with)\s+(?:all\s+)?fees,?)?\s*"
                      r"(?:is|of|=|:)\s*(?:\u20b9|inr\s*|rs\.?\s*)(\d[\d,]*(?:\.\d+)?)")
CHECKOUT_ADD = (LEAD + r"(?:please )?(?:add|put) (.+?)(?: (?:to|in|into) (?:my|the) cart)?\s*(?:,\s*)?"
                r"(?:and then|and|then) (?:please )?(?:(?:show|give)(?: me)? (?:the |a |my )?"
                r"(?:checkout|order) preview|preview (?:my |the )?(?:checkout|order))")


class CheckoutSelection(Proposal):
    dishRef: str
    restaurantRef: str | None = None
    quantity: int
    spendingLimit: int | None = None


def requested_quantity(message):
    number = r"\d+|" + "|".join(QUANTITY_WORDS)
    values = re.findall(rf"\bfor\s+({number})\b|\b({number})\s+(?:servings?|portions?|plates?)\b|"
                        rf"\b(?:add|put|order)\s+({number})\b", message.casefold())
    quantities = {QUANTITY_WORDS.get(value, int(value) if value.isdigit() else 0)
                  for group in values for value in group if value}
    if len(quantities) == 1 and 1 <= next(iter(quantities)) <= 100:
        return quantities.pop()
    return None


def checkout_add_intent(message):
    return bool(re.match(LEAD + r"(?:please )?(?:add|put)\b", message.casefold()) and re.search(
        r"\b(?:checkout preview|order preview|preview (?:my |the )?(?:order|checkout))\b", message.casefold()))


def checkout_selection(message, price_cap):
    text = " ".join(message.casefold().split()).rstrip(".!?")
    cap = price_cap(text)
    # Accept only this complete protective clause; retain every other trailing
    # instruction so the full-message grammar rejects contradictions/injection.
    text = re.sub(r"[.;]\s*do not place the order$", "", text)
    budget = re.search(r"(?:[.;]\s*|\s+)(?:" + BUDGET_DECLARATION + r")$", text)
    ceiling = re.search(r" (" + CEILING + r")$", text)
    suffix = budget or ceiling
    if suffix:
        if cap is None or cap < 1:
            return None
        text = text[:suffix.start()].rstrip(". ,;")
    match = re.fullmatch(CHECKOUT_ADD, text)
    quantity = requested_quantity(message)
    if not match or quantity is None:
        return None
    reference = re.sub(r"^(?:\d+|" + "|".join(QUANTITY_WORDS) + r")\s+", "", match[1])
    reference = re.sub(r"^(?:servings?|portions?|plates?)\s+(?:of\s+)?", "", reference)
    parts = re.split(r"\s+(?:from|at)\s+", reference, maxsplit=1)
    if not re.search(r"\w", parts[0]) or len(parts) == 2 and not parts[1]:
        return None
    return CheckoutSelection(dishRef=parts[0], restaurantRef=parts[1] if len(parts) == 2 else None,
                             quantity=quantity, spendingLimit=cap)


def intent_kind(message: str):
    text = message.casefold()
    if checkout_add_intent(message):
        return OrderProposal
    for pattern, schema in (
        (r"order\s+(?!status\b|tracking\b|history\b)", OrderProposal),
        (r"add\b", AddProposal),
        (r"(?:preview|show me (?:the |my )?(?:checkout|order preview))\b", PreviewProposal),
        (r"(?:cancel|prepare to cancel)\b", CancelProposal),
    ):
        if re.match(LEAD + pattern, text):
            return schema
    return None


def delegated_order(message: str) -> bool:
    """Explicit permission to choose one item. Broader language stays review-only."""
    match = re.fullmatch(LEAD + r"order (?:something|anything|a meal|a dish|one dish)\b(.*)", message.casefold())
    if not match:
        return False
    tail = re.sub(r"\b(?:that arrives )?(?:within|under|up to|in)\s+\d{1,4}\s*(?:minutes?|mins?)\b", "", match[1])
    tail = re.sub(CEILING, "", tail)
    terms = "|".join(re.escape(tag.replace("_", " ")) for tag in sorted(TERMS, key=len, reverse=True))
    tail = re.sub(rf"\b(?:no|without|avoid)\s+(?:{terms})\b", "", tail)
    tail = re.sub(r"\b(?:(?:i am|i'm|only)\s+)?(?:vegetarian|jain|eggetarian)\b|\bspicy\b", "", tail)
    return not tail.strip(" ,.!?")


def delivery_limit(message):
    match = re.search(r"(?i)\b(?:within|under|up to|in)\s+(\d{1,4})\s*(?:minutes?|mins?)\b", message)
    return int(match[1]) if match else None


def exact_dish_query(message):
    match = re.fullmatch(LEAD + r"order (?:\d+\s+|(?:one|two|three|four|five|six|seven|eight|nine|ten)\s+)?"
                         r"([a-z][a-z -]*?)(?:\s+(?:for|from|under|within|with|without)\b.+)?[.!?]*",
                         message.casefold())
    if not match or match[1].strip() in {"a meal", "a dish", "one dish"}:
        return None
    query = match[1].strip().removeprefix("a ").removeprefix("an ")
    return query if query.split()[0] not in {"from", "something", "anything", "it", "that", "my"} else None


def matches_dish(query, name):
    def words(value):
        return [token.removesuffix("s") for token in re.findall(r"\w+", value.casefold())]

    return words(query) in (words(name), words(name.split(" (", 1)[0]))


def quantity_edit(message):
    words = QUANTITY_WORDS
    match = re.fullmatch(LEAD + r"(?:make it|set (?:the )?quantity to) ([a-z]+|[0-9]{1,3})[.!?]*",
                         message.casefold())
    if not match:
        return None
    value = match[1]
    return int(value) if value.isdecimal() else words.get(value, 0)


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
    if re.fullmatch(LEAD + r"(?:preview (?:my |the )?(?:order|checkout)|show me (?:the |my )?order preview|order my cart)", text):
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
    order = re.fullmatch(LEAD + r"order (.+)", text)
    match = match or order
    if not match:
        return None
    reference = match[1]
    quantity = 1
    words = QUANTITY_WORDS
    first, sep, rest = reference.partition(" ")
    if sep and (first.isascii() and first.isdecimal() or first in words):
        if first.isdecimal() and len(first) > 3:
            return None
        quantity = int(first) if first.isdecimal() else words[first]
        reference = rest
    if not 1 <= quantity <= 100:
        return None
    if re.fullmatch(r"d[0-9]{4}", reference):
        dish = reference.upper()
    else:
        pronoun = reference in {"it", "that", "that dish"}
        if order and pronoun:
            return None  # "Order it" could refer to an existing cart item.
        ids = {entry["id"] for entry in recent_entities(history)
               if re.fullmatch(r"D[0-9]{4}", entry["id"]) and
               ((pronoun and entry.get("complete")) or
                (entry.get("uniqueName") and (entry.get("name") or "").casefold() == reference))}
        if len(ids) != 1:
            return None
        dish = next(iter(ids))
    if order:
        return OrderProposal(action="add_and_preview", dishId=dish, quantity=quantity, spendingLimit=cap)
    return AddProposal(action="add_to_cart", dishId=dish, quantity=quantity, spendingLimit=cap)
