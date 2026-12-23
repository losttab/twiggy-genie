export class CommerceError extends Error {
  status: number;
  constructor(code: string, status = 409) {
    super(code);
    this.status = status;
  }
}
export function requireThat(ok: unknown, code: string, status = 409): asserts ok {
  if (!ok) throw new CommerceError(code, status);
}

export type Diet = "veg" | "jain" | "eggetarian" | "nonveg";
export type Dish = {
  id: string;
  name: string;
  restaurant_id: string;
  veg_type: string;
  allergens: string[];
  jain_friendly: boolean;
  price: number;
  rating: number;
  prep_minutes: number;
  spice_level: number;
};
export type Profile = {
  diet: Diet;
  allergens: string[];
  budget: number;
  city: string;
  address: string | null;
  revision: string;
  lat: number | null;
  lng: number | null;
};

const aliases = new Map(
  Object.entries({
    peanuts: "peanut",
    groundnut: "peanut",
    groundnuts: "peanut",
    eggs: "egg",
    milk: "dairy",
    lactose: "dairy",
    tree_nuts: "tree_nut",
    treenut: "tree_nut",
    treenuts: "tree_nut",
    wheat: "gluten",
    soya: "soy",
    soybean: "soy",
    shell_fish: "shellfish",
  }),
);
const known = new Set(["peanut", "tree_nut", "dairy", "gluten", "shellfish", "egg", "soy"]);

function normalize(values: string[]) {
  requireThat(Array.isArray(values), "SAFETY_DATA_MISSING");
  return values.flatMap((value) => {
    requireThat(typeof value === "string", "SAFETY_DATA_MISSING");
    const key = value.trim().toLowerCase().replace(/[ -]+/g, "_");
    if (key === "nuts" || key === "nut") return ["peanut", "tree_nut"];
    const tag = aliases.get(key) ?? key;
    requireThat(known.has(tag), "UNKNOWN_ALLERGEN");
    return [tag];
  });
}

export function policy(diet: Diet, allergens: string[]) {
  const excluded = new Set(normalize(allergens));
  return (dish: Dish) => {
    requireThat(
      ["veg", "egg", "nonveg"].includes(dish.veg_type) && typeof dish.jain_friendly === "boolean",
      "SAFETY_DATA_MISSING",
    );
    const tags = normalize(dish.allergens);
    if (dish.veg_type === "egg") tags.push("egg");
    if (tags.some((tag) => excluded.has(tag))) return "ALLERGEN_CONFLICT";
    if (diet === "nonveg") return;
    if (tags.includes("shellfish")) return "DIET_CONFLICT";
    if (diet === "eggetarian" && dish.veg_type !== "nonveg") return;
    if (dish.veg_type !== "veg" || tags.includes("egg")) return "DIET_CONFLICT";
    if (diet === "veg" || (diet === "jain" && dish.jain_friendly)) return;
    return "DIET_CONFLICT";
  };
}
