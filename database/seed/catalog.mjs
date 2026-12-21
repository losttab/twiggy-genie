import { readFileSync } from "node:fs";
import { z } from "zod";

const text = z.string().trim().min(1);
const rating = z.number().min(0).max(5);
const restaurant = z.strictObject({
  id: text, name: text, city: text, cuisine: text, description: text,
  lat: z.number().min(-90).max(90), lng: z.number().min(-180).max(180),
  rating, open_hours: z.string().regex(/^([01]\d|2[0-3]):[0-5]\d-([01]\d|2[0-3]):[0-5]\d$/),
  is_open: z.boolean(), price_band: z.int().min(1).max(4)
});
const dish = z.strictObject({
  id: text, restaurant_id: text, name: text, veg_type: z.enum(["veg","egg","nonveg"]),
  jain_friendly: z.boolean(), spice_level: z.int().min(0).max(5),
  allergens: z.array(text), price: z.int().positive(), prep_minutes: z.int().positive(), rating
}).refine(d => !d.jain_friendly || d.veg_type === "veg");

function read(table, schema, count, prefix, width) {
  const path = new URL("../../data/twiggy_genie_v1/" + table + ".json", import.meta.url);
  const rows = z.array(schema).length(count).parse(JSON.parse(readFileSync(path, "utf8")));
  const ids = new Set(rows.map(row => row.id));
  for (let n = 1; n <= count; n++) {
    if (!ids.has(prefix + String(n).padStart(width, "0"))) throw Error("Invalid IDs in " + table);
  }
  return rows;
}

export function catalog() {
  const restaurants = read("restaurants", restaurant, 120, "R", 3);
  const dishes = read("dishes", dish, 3000, "D", 4);
  for (const r of restaurants) {
    if (dishes.filter(d => d.restaurant_id === r.id).length !== 25) throw Error("Invalid menu " + r.id);
  }
  return { restaurants, dishes };
}

// Only schema-defined table and column identifiers enter SQL. Values stay bound.
export async function seed(query) {
  for (const [name, rows] of Object.entries(catalog())) {
    const table = "public." + name;
    const updates = Object.keys(rows[0]).filter(k => k !== "id").map(k => k + "=excluded." + k);
    const values = [JSON.stringify(rows)];
    // Bind serialized JSON as text so postgres.js does not encode it a second time.
    await query(`insert into ${table} select * from jsonb_populate_recordset(null::${table}, $1::text::jsonb)
      on conflict (id) do update set ${updates.join(",")}`, values);
    const [result] = await query(`select count(*)::int as matches from ${table} t
      join jsonb_array_elements($1::text::jsonb) src on t.id = src->>'id' where to_jsonb(t) = src`, values);
    if (result.matches !== rows.length) throw Error("Catalog verification failed for " + name);
  }
}
