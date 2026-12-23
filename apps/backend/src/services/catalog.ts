import { z } from "zod";
import { policy, requireThat, type Profile, type Dish } from "../guardrails/food.ts";
import type { Query } from "./database.ts";

export type Restaurant = {
  id: string;
  name: string;
  city: string;
  cuisine: string;
  lat: number;
  lng: number;
  is_open: boolean;
  rating: number;
  price_band: number;
  open_hours: string;
};
const centers = new Map(
  Object.entries({
    bengaluru: [12.9716, 77.5946],
    mumbai: [19.076, 72.8777],
    delhi: [28.6139, 77.209],
    pune: [18.5204, 73.8567],
    hyderabad: [17.385, 78.4867],
    chennai: [13.0827, 80.2707],
  }),
);

export function travel(r: Restaurant, p: Profile) {
  const precise = p.lat != null && p.lng != null && p.city.toLowerCase() === r.city.toLowerCase();
  const point = precise ? [p.lat!, p.lng!] : centers.get(r.city.toLowerCase());
  requireThat(point, "DESTINATION_REQUIRED");
  const rad = Math.PI / 180;
  const a =
    Math.sin(((point[0] - r.lat) * rad) / 2) ** 2 +
    Math.cos(point[0] * rad) *
      Math.cos(r.lat * rad) *
      Math.sin(((point[1] - r.lng) * rad) / 2) ** 2;
  const km = 12742 * Math.asin(Math.min(1, Math.sqrt(a)));
  return {
    travelMinutes: Math.ceil((km * 60) / 25),
    destination: precise ? "coordinates" : "city_center",
  };
}

const spice = z.coerce.number().int().min(0).max(5);
const text = z.string().trim().min(1).max(100);
const filters = z.strictObject({
  city: text.optional(),
  cuisine: text.optional(),
  diet: z.enum(["veg", "jain", "eggetarian", "nonveg"]).optional(),
  allergens: z.union([text.transform((s) => s.split(",")), z.array(text)]).default([]),
  minSpice: spice.default(0),
  maxSpice: spice.default(5),
  minPrice: z.coerce.number().nonnegative().default(0),
  maxPrice: z.coerce.number().positive().default(2147483647),
  minRating: z.coerce.number().min(0).max(5).default(0),
  maxEta: z.coerce.number().positive().default(1440),
  availability: z.enum(["open", "closed", "all"]).default("open"),
  sort: z.enum(["rating", "price", "eta"]).default("rating"),
});

async function matches(q: Query, p: Profile, input: unknown, menuId?: string) {
  const f = filters.parse(input);
  const personal = policy(p.diet, p.allergens);
  const extra = policy(f.diet ?? "nonveg", f.allergens);
  const restaurants = await q<Restaurant>(
    `select id,name,city,cuisine,lat,lng,is_open,
    rating::float8,price_band,open_hours from restaurants where
    ($1::text is null and lower(city)=lower($2) or id=$1)
    and ($3::text is null or lower(cuisine)=lower($3)) and rating >= $4`,
    [menuId ?? null, f.city ?? p.city, f.cuisine ?? null, f.minRating],
  );
  if (menuId) requireThat(restaurants.length, "RESTAURANT_NOT_FOUND", 404);
  const dishes = await q<Dish>(
    `select d.*,rating::float8 as rating from dishes d
    where restaurant_id in (select jsonb_array_elements_text($1::text::jsonb))
    and price between $2 and $3 and spice_level between $4 and $5 order by id`,
    [JSON.stringify(restaurants.map((r) => r.id)), f.minPrice, f.maxPrice, f.minSpice, f.maxSpice],
  );
  const results = restaurants.flatMap((r) => {
    if (!menuId && f.availability !== "all" && r.is_open !== (f.availability === "open")) return [];
    const trip = travel(r, p);
    const items = dishes
      .filter((d) => d.restaurant_id === r.id && !personal(d) && !extra(d))
      .map((d) => ({ ...d, etaMinutes: d.prep_minutes + trip.travelMinutes }))
      .filter((d) => d.etaMinutes <= f.maxEta);
    if (!menuId && !items.length) return [];
    return [
      {
        ...r,
        ...trip,
        items,
        minPrice: items.length ? Math.min(...items.map((d) => d.price)) : null,
        etaMinutes: items.length ? Math.min(...items.map((d) => d.etaMinutes)) : null,
      },
    ];
  });
  if (menuId) return results;
  return results.sort(
    (a, b) =>
      (f.sort === "price"
        ? a.minPrice! - b.minPrice!
        : f.sort === "eta"
          ? a.etaMinutes! - b.etaMinutes!
          : b.rating - a.rating) || a.id.localeCompare(b.id),
  );
}

export function search(q: Query, p: Profile, input: unknown) {
  return matches(q, p, input);
}

export async function menu(q: Query, p: Profile, id: string) {
  return (await matches(q, p, {}, id))[0];
}
