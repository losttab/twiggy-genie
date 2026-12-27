# Twiggy Genie demo guide

This is a suggested demonstration, not an additional competition rule. The supplied brief does not specify a video length, portal or recording format. Confirm organizer instructions before uploading.

## Open and explain

1. Open https://twiggy-genie-brown-one.vercel.app/. Show the three-panel workspace, mobile drawers, light/dark themes and "Good food. Less thinking." headline.
2. Sign up and confirm email if requested, or log in with your own disposable test account. Do not show its password, browser storage, network Authorization headers or provider dashboards in a recording.
3. Set a Bengaluru profile with an address, vegetarian diet, relevant allergens and budget. Saved budget is a preference; an explicitly stated spending limit is a hard cap. Address coordinates are optional; city-only profiles use the documented city-center ETA fallback.

## Deterministic cart and preview — no paid inference needed

Use a fresh empty cart and an account compatible with the chosen dish. Verify its current menu first; do not rely on a recorded price if the catalog changes.

For the current catalog fixture, D2114 is Mysore Masala Dosa (Regular) at Sweet Corner 85/R085, INR 272. Enter:

```text
Order one D2114 up to INR 300
```

This bounded explicit command uses deterministic authorization and the same commerce services; it does not need Groq inference. Show the authoritative cart quantity, payable total, ETA, hard limit and pending confirmation. Explain that the current fee policy adds zero fees, but backend payable total remains authoritative.

To demonstrate the corrected compound follow-up after that exact dish has been recommended in a conversation:

```text
Add 1 Mysore Masala Dosa (D2114) from Sweet Corner 85 to my cart and preview the order. My total budget, including all fees, is ₹300. Do not place the order.
```

Duplicate dish names exist, including multiple Regular variants at that restaurant. The validated prior dish ID disambiguates the request; if it is genuinely ambiguous, clarification is correct. Use an empty cart or explicitly clear the demonstration cart first. A preview is not an order.

User-supplied hosted screenshots now show this exact request returning add_to_cart and preview_order, D2114 quantity one, total INR 272, limit INR 300 and ETA 18 minutes. A later explicit confirmation produced simulator order b5cb3962-083a-43e2-8c2e-105c0013284d and an empty cart. Additional user-supplied hosted screenshot evidence verifies tracking this simulator order and its displayed DELIVERED status: 1 x Mysore Masala Dosa (Regular), INR 272, with an 18-minute delivery estimate at placement. This does not establish actual elapsed delivery time. Replay, cancellation and cleanup for that order remain unverified. This is observed evidence, not permission to repeat placement.

Show quantity edits and item removal through the cart. Increasing the fixture to two exceeds the INR 300 cap and must fail without partially changing the cart. A changed cart invalidates a previous confirmation. No client computes final prices.

## Natural-language discovery — only with bounded inference approval

Examples for a separately approved live-agent recording:

```text
Find vegetarian South Indian food in Bengaluru under INR 300.
Order something spicy under INR 300 within 30 minutes, no peanuts, vegetarian.
```

The first is discovery and must not mutate the cart. The second is bounded delegation: a suitable verified dish may be selected and previewed, but never purchased automatically. Missing matches, ambiguity and provider limits are legitimate states to show. Do not rehearse by repeatedly spending inference tokens without a budget. Do not present the historical task success rate as current-model performance.

## Safety and confirmation

- Show a saved dietary restriction and an explicit chat exclusion such as no dairy. Chat exclusions affect the shared cart across conversations without modifying the permanent profile. Remove a chat restriction only through the documented explicit removal workflow.
- Attempt an incompatible selection; explain the structured rejection. Never weaken allergies for the recording.
- Show that checkout requires a live confirmation bound to the current cart/profile/safety state and a separate explicit user action. Above INR 2,000 a second exact-total acknowledgement is required; exceeding a saved preference requires consent. A hard cap cannot be waived by consent.
- Stop at the approval screen in the current demonstration. The previously authorized INR 92 simulator order was placed, tracked, cancelled and cleaned up; that authorization cannot be reused. A new order requires specific approval. The project has no real payment or restaurant fulfilment integration.
- Tracking is a simulator that catches up from PostgreSQL time on access. Cancellation is allowed only while the effective status is PLACED or ACCEPTED; it is not available indefinitely.

## External MCP demonstration

Use https://twiggy-genie-t2vf.onrender.com/mcp with Streamable HTTP and a fresh per-user bearer from POST /api/eval/token. Follow the README. MCP Inspector 2.21.0 CLI has been verified with discovery, strict schema validation and read tools; its current Node floor is 24.22.1 on the Node 24 line. An isolated compatible tool executable was used without changing project dependencies.

Show the eight tool names, search, menu and empty cart. Do not execute place_order or cancel_order during an unapproved recording. Keep bearer values in a private ignored configuration file or the client's private authentication controls; never put them into a shell argument, README or video. Sign out and clean up only your test account afterward.

## Honest closing statement

The demo proves the displayed journey, not all unseen intents. Quote M6/M7.4 metrics from their preserved scorecards, distinguish automated scores from manual reviews, and state that later affordability/routing patches have deterministic/public HTTP coverage but no newly authorized paid quality evaluation. Explain the remaining launch checklist items rather than concealing them.
