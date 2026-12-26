from collections import defaultdict
from math import asin, ceil, cos, radians, sin, sqrt

from .conversation_food import effective
from .food import CommerceError, conflict, normalize
from .schemas.commerce import Filters

CENTERS = {
    "bengaluru": (12.9716, 77.5946), "mumbai": (19.076, 72.8777),
    "delhi": (28.6139, 77.209), "pune": (18.5204, 73.8567),
    "hyderabad": (17.385, 78.4867), "chennai": (13.0827, 80.2707),
}


def travel(restaurant: dict, profile: dict) -> dict:
    city = restaurant["city"].lower()
    precise = (profile["lat"] is not None and profile["lng"] is not None
               and profile["city"].lower() == city)
    point = (profile["lat"], profile["lng"]) if precise else CENTERS.get(city)
    if not point:
        raise CommerceError("DESTINATION_REQUIRED")
    lat, lng = point
    a = (sin(radians(lat - restaurant["lat"]) / 2) ** 2
         + cos(radians(lat)) * cos(radians(restaurant["lat"]))
         * sin(radians(lng - restaurant["lng"]) / 2) ** 2)
    km = 12742 * asin(min(1, sqrt(a)))
    return {"travelMinutes": ceil(km * 60 / 25),
            "destination": "coordinates" if precise else "city_center"}


def search(conn, profile: dict, filters: Filters, menu_id: str | None = None) -> list[dict]:
    f = filters
    extra = f.allergens.split(",") if isinstance(f.allergens, str) else f.allergens
    diet, excluded = effective(conn, profile)
    excluded |= normalize(extra)
    restaurants = conn.execute(
        """select id,name,city,cuisine,lat,lng,is_open,rating::float8,price_band,open_hours
           from restaurants where ((%s::text is null and lower(city)=lower(%s)) or id=%s)
           and (%s::text is null or lower(cuisine)=lower(%s)) and rating >= %s""",
        (menu_id, f.city or profile["city"], menu_id, f.cuisine, f.cuisine, f.minRating),
    ).fetchall()
    if menu_id and not restaurants:
        raise CommerceError("RESTAURANT_NOT_FOUND", 404)
    dishes = defaultdict(list)
    for dish in conn.execute(
        """select id,restaurant_id,name,veg_type,jain_friendly,spice_level,allergens,
                  price,prep_minutes,rating::float8 from dishes
           where restaurant_id=any(%s::text[]) and price between %s and %s
           and spice_level between %s and %s order by id""",
        ([r["id"] for r in restaurants], f.minPrice, f.maxPrice, f.minSpice, f.maxSpice),
    ):
        dishes[dish["restaurant_id"]].append(dish)

    results = []
    for restaurant in restaurants:
        if not menu_id and f.availability != "all" and restaurant["is_open"] != (f.availability == "open"):
            continue
        trip = travel(restaurant, profile)
        items = []
        for dish in dishes[restaurant["id"]]:
            if conflict(dish, diet, excluded) or (f.diet and conflict(dish, f.diet, excluded)):
                continue
            eta = dish["prep_minutes"] + trip["travelMinutes"]
            if eta <= f.maxEta:
                items.append({**dish, "etaMinutes": eta})
        if items or menu_id:
            results.append({
                **restaurant, **trip, "items": items,
                "minPrice": min((d["price"] for d in items), default=None),
                "etaMinutes": min((d["etaMinutes"] for d in items), default=None),
            })
    if not menu_id:
        def rank(row):
            score = {"price": row["minPrice"], "eta": row["etaMinutes"], "rating": -row["rating"]}
            return score[f.sort], row["id"]

        results.sort(key=rank)
    return results
