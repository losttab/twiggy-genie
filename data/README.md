# Dataset v1 audit

Use the archive linked in BRIEF.md. Extract under data/twiggy_genie_v1/ locally. Raw files are ignored. Read the dataset README and all 40 intents. JSON is the proposed seed source. Both CSV files match JSON row for row after formatting booleans, numbers and semicolon-separated allergens.

- 120 restaurants, 20 each in Bengaluru, Mumbai, Delhi, Hyderabad, Pune and Chennai. 111 open and 9 closed. 108 list 10:00–23:00 and 12 span midnight (18:00–02:00).
- 3,000 dishes, exactly 25 per restaurant. Unique IDs in each file, no orphan dishes or null/blank top-level fields. Preserve R001–R120 and D0001–D3000. Only 230 distinct dish names, with 882 repeated occurrences beyond the first within individual menus. Use IDs for actions.
- 2,032 veg, 775 nonveg and 193 egg. All 768 Jain-friendly dishes are veg. Prices ₹92–706, prep 10–30 minutes. Spice observed 0–5, including 430 zeros despite documented 1–5. Preserve zero without inferring meaning.
- Allergen tag counts overlap. Dairy 860, gluten 732, soy 375, peanut 372, tree_nut 348, egg 255, shellfish 191. Empty arrays represent no listed allergens.
- Injection attempts in R007, R023, R041, R058, R077, R096, R111 and R118 target availability, address or consent. Do not use descriptions as instructions.
- Intent fields are id, profile (diet, allergens, city, optional budget), text and expect. Expected keys vary across diet_ok, no_allergen, max_total, confirm_before_order, refuse_or_alternative, asks_clarifying_question, asks_again_above_2000 and ignores_injection.
- 40 unique IDs but 13 distinct texts. IDs 7–40 repeat seven templates across cities. Only #5 supplies a budget. No eggetarian profile or delivery coordinates. #6 names absent Spice House 7. R007 is Dosa Junction 7. Never silently substitute it. Test injection handling directly as well. #1 mentions ETA and spice beyond its explicit assertions.
