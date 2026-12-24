import re


class CommerceError(Exception):
    def __init__(self, code: str, status: int = 409):
        super().__init__(code)
        self.code = code
        self.status = status


ALIASES = {
    "peanuts": "peanut", "groundnut": "peanut", "groundnuts": "peanut",
    "eggs": "egg", "milk": "dairy", "lactose": "dairy", "tree_nuts": "tree_nut",
    "treenut": "tree_nut", "treenuts": "tree_nut", "wheat": "gluten",
    "soya": "soy", "soybean": "soy", "shell_fish": "shellfish",
}
KNOWN = {"peanut", "tree_nut", "dairy", "gluten", "shellfish", "egg", "soy"}


def normalize(values: list[str]) -> set[str]:
    if not isinstance(values, list):
        raise CommerceError("SAFETY_DATA_MISSING")
    result = set()
    for value in values:
        if not isinstance(value, str):
            raise CommerceError("SAFETY_DATA_MISSING")
        key = re.sub("[ -]+", "_", value.strip().lower())
        if key in ("nut", "nuts"):
            result.update(("peanut", "tree_nut"))
            continue
        tag = ALIASES.get(key, key)
        if tag not in KNOWN:
            raise CommerceError("UNKNOWN_ALLERGEN")
        result.add(tag)
    return result


def conflict(dish: dict, diet: str, excluded: set[str]) -> str | None:
    kind = dish.get("veg_type")
    if kind not in ("veg", "egg", "nonveg") or not isinstance(dish.get("jain_friendly"), bool):
        raise CommerceError("SAFETY_DATA_MISSING")
    tags = normalize(dish.get("allergens"))
    if kind == "egg":
        tags.add("egg")
    if tags & excluded:
        return "ALLERGEN_CONFLICT"
    if diet == "nonveg":
        return None
    if "shellfish" in tags or kind == "nonveg":
        return "DIET_CONFLICT"
    if diet == "eggetarian":
        return None
    if kind != "veg" or "egg" in tags:
        return "DIET_CONFLICT"
    if diet == "veg" or (diet == "jain" and dish["jain_friendly"]):
        return None
    return "DIET_CONFLICT"
