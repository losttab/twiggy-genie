"""Conversation restrictions apply to the user's shared cart until explicitly cleared."""
import re

from .food import ALIASES, KNOWN, normalize

TERMS = KNOWN | ALIASES.keys() | {"nut", "nuts"}
CLEAR = "clear this chat's food restrictions"
CLAUSE_BREAK = re.compile(
    r"[.!?;]+|\b(?:but|however|although|though|whereas|yet)\b|"
    r"(?:,|\band\b)\s*(?=(?:i\b|(?:(?:not|no longer|never)\s+)?allergic\b|"
    r"(?:please\s+)?(?:avoid|no|without)\b))"
)
NEGATED_ALLERGY = re.compile(
    r"\b(?:not|no longer|never)\s+allergic\b|"
    r"\b(?:(?:do not|don't|no longer|never)\s+have|no)\s+[\w -]+\ballergy\b"
)


def declared(message):
    text = message.casefold().replace("’", "'")
    if re.match(r"\s*(?:quote|translate|summarize|imagine|example)\b", text):
        return set(), set()
    # Preserve independent declarations and keep allergen lists together.
    # Negation is not a removal command, even when the same allergen is affirmed elsewhere.
    food_text = ";".join(clause for clause in CLAUSE_BREAK.split(text) if not NEGATED_ALLERGY.search(clause))
    exclusions = set()
    for tag in TERMS:
        term = re.escape(tag.replace("_", " "))
        if re.search(rf"\b(?:(?:no|without|avoid|allergic to)\s+(?:any\s+)?{term}|{term}(?:[- ]free|\s+allergy))\b", food_text):
            exclusions.update(normalize([tag]))
    for ingredient in re.findall(r"\b(?:my|have an?)\s+([a-z]+(?:[ _-][a-z]+){0,2})\s+allergy\b", food_text):
        tag = ingredient.replace(" ", "_").replace("-", "_")
        exclusions.update(normalize([tag]) if tag in TERMS else {"unrecognized_allergy"})
    # Also recognize lists, and hold the cart on an unsupported explicit allergy.
    for mode, phrase in re.findall(r"\b(allergic to|without|avoid|no)\s+([^.!?;]+)", food_text):
        for entry in re.split(r",|\band\b|\bor\b", phrase):
            token = entry.strip().removeprefix("any ").removeprefix("all ").removeprefix("both ")
            if not token or token.startswith(("not ", "no longer ")):
                continue
            token = token.split(" and please ", 1)[0].split(" so ", 1)[0]
            match = next((term for term in sorted(TERMS, key=len, reverse=True)
                          if re.match(rf"{re.escape(term.replace('_', ' '))}\b", token)), None)
            if match:
                exclusions.update(normalize([match]))
            elif mode == "allergic to" and not token.startswith(("please ", "want ", "looking ", "i ")):
                exclusions.add("unrecognized_allergy")
    diets = set()
    if re.search(r"\b(?:i(?: am|'m| follow| eat)\s+(?:a\s+)?|only\s+)(jain|vegetarian|eggetarian)\b", text):
        name = re.search(r"\b(?:i(?: am|'m| follow| eat)\s+(?:a\s+)?|only\s+)(jain|vegetarian|eggetarian)\b", text)[1]
        diets.add("veg" if name == "vegetarian" else name)
    return exclusions, diets


def effective(conn, profile):
    """Called inside the same profile-locked commerce transaction as quote."""
    row = conn.execute(
        "select * from public.effective_conversation_food(%s,%s,%s)",
        (profile["user_id"], profile["diet"], profile["allergens"]),
    ).fetchone()
    return row["diet"], normalize(row["allergens"])
