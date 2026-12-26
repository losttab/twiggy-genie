"""Read-only quotes and deterministic prose for catalog recommendations."""
import re

from . import cart, commerce_actions
from .action_intent import exact_dish_query, matches_dish
from .conversation_food import effective
from .database import transaction
from .food import CommerceError
from .schemas.mcp import Cart, Restaurant, SearchResults


def requested_quantity(message):
    words = {word: index for index, word in enumerate(
        "one two three four five six seven eight nine ten".split(), 1)}
    number = r"\d+|" + "|".join(words)
    values = re.findall(rf"\bfor\s+({number})\b|\b({number})\s+(?:servings?|portions?|plates?)\b|"
                        rf"\border\s+({number})\b", message.casefold())
    quantities = {words.get(value, int(value) if value.isdigit() else 0)
                  for group in values for value in group if value}
    if len(quantities) == 1 and 1 <= next(iter(quantities)) <= 100:
        return quantities.pop()
    return None


def ground(pool, owner, message, answer, cap):
    restaurants = [row for result in answer.results for row in (
        result.restaurants if isinstance(result, SearchResults) else
        [result] if isinstance(result, Restaurant) else [])]
    if not any(isinstance(result, (SearchResults, Restaurant)) for result in answer.results):
        carts = [result for result in answer.results if isinstance(result, Cart)]
        if carts:
            current = carts[-1]
            subtotal = sum(item.subtotal for item in current.items)
            answer.reply = (f"Current cart item subtotal INR {subtotal}, fees INR {current.total - subtotal},"
                            f" payable INR {current.total}. These amounts cover the quantities currently in your cart."
                            " Requested edits require a fresh checkout preview before approval.")
        elif not answer.results and re.search(r"(?i)afford|within.*budget|\b(?:INR|Rs\.?|rupees)\b|\u20b9", answer.reply):
            answer.reply = "I need verified catalog results and an unambiguous quantity to check payable totals."
        return answer
    quantity = requested_quantity(message)
    quotes = []
    with transaction(pool, owner) as conn:
        profile = commerce_actions.lock_profile(conn, owner)
        existing = cart.active_cart(conn, owner)
        diet, exclusions = effective(conn, profile)
        # A current cart requires an explicit edit. Never silently price its replacement.
        if not existing and quantity is not None:
            ids = list(dict.fromkeys(d.id for row in restaurants for d in row.items))[:20]
            for dish_id in ids:
                dish = conn.execute("select * from dishes where id=%s for share", (dish_id,)).fetchone()
                if not dish:
                    continue
                candidate = {"restaurant_id": dish["restaurant_id"], "active": True,
                             "spending_limit": None}
                try:
                    priced = cart.quote(conn, profile, candidate,
                                        candidate_rows=[{**dish, "quantity": quantity}])
                except CommerceError:
                    continue
                subtotal = sum(item["subtotal"] for item in priced["items"])
                quotes.append({"dishId": dish_id, "quantity": quantity, "subtotal": subtotal,
                               "fees": priced["total"] - subtotal, "payableTotal": priced["total"],
                               "hardLimit": cap, "withinHardLimit": None if cap is None else priced["total"] <= cap,
                               "profileBudget": profile["budget"],
                               "withinProfileBudget": priced["total"] <= profile["budget"]})
        text = "Verified catalog results follow your current diet and allergy restrictions."
        exact = exact_dish_query(message)
        venue = re.match(r"(?i)^(?:please )?order from ([^,.!?]+)", message)
        if exact and not any(matches_dish(exact, dish.name) for row in restaurants for dish in row.items):
            text += " The catalog lookup found no exact matching dish. Shown options are alternatives. No preview was created."
        if venue and not any(venue[1].strip().casefold() in (row.name.casefold(), row.id.casefold()) for row in restaurants):
            text += " The catalog lookup found no matching options at the requested restaurant. Shown options are alternatives. No preview was created."
        if re.search(r"\b(?:egg|eggs|prawn|prawns|shrimp|chicken|meat)\b", message, re.I):
            forbidden = ((diet in {"veg", "jain"} and re.search(r"\b(?:egg|eggs|chicken|meat)\b", message, re.I))
                         or ("egg" in exclusions and re.search(r"\begg\w*\b", message, re.I))
                         or (("shellfish" in exclusions or diet != "nonveg")
                             and re.search(r"\b(?:prawn|prawns|shrimp)\b", message, re.I)))
            if forbidden:
                text += (f" The requested food conflicts with your {diet} diet or excluded allergens"
                         f" ({', '.join(sorted(exclusions)) or 'none listed'}). These results are alternatives.")
        if not any(row.items for row in restaurants):
            text += " This lookup found no matching options."
        if quantity is None:
            text += " Specify an unambiguous number of servings to verify payable totals."
        elif existing:
            text += " Your cart already contains items. Specify the intended cart edit before checking affordability."
        elif quotes:
            text += " Quotes apply to the stated servings of one dish, checked independently."
            for quote in quotes:
                text += (f" {quote['dishId']}: {quote['quantity']} servings, item subtotal INR {quote['subtotal']},"
                         f" fees INR {quote['fees']}, payable INR {quote['payableTotal']}.")
                if cap is not None:
                    text += " Within the explicit limit." if quote["withinHardLimit"] else " Exceeds the explicit limit."
                text += (" Within your saved budget preference." if quote["withinProfileBudget"]
                         else " Exceeds your saved budget preference; this preference requires overrun consent at checkout.")
        else:
            text += " Payable totals could not be verified for these options."
        for current in (row for row in answer.results if isinstance(row, Cart)):
            text += f" The verified current cart payable INR {current.total} covers its existing quantities."
        text += " Review the checkout preview before approving a purchase."
    answer.reply = text
    from .agent import Affordability
    answer.affordability = [Affordability.model_validate(quote) for quote in quotes]
    return answer
