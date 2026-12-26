# M6 evaluation

The [M7.4 controlled evaluation](baselines/8e98dd5-m74.md) records the regression gate and the safety stop after 29 of 40 original intents. Completed raw checkpoints are ignored under `evals/runs/m74/`.

The runner reads the original 40 cases from the extracted v1 dataset. It preserves their IDs, profile fields, prompt text and expected outcomes. The run records the SHA-256 of the original intent file. The evaluation endpoint requires a budget, so cases without one receive a default INR 500 profile preference. The original expected maximum total remains a separate assertion.

## Reproduce from the repository root

Use the existing backend virtual environment, an extracted catalog and local PostgreSQL binaries. The runner refuses non-disposable DSNs. A live run requires the configured GROQ_API_KEY and uses the configured GROQ_MODEL or the backend default. No hosted Supabase credentials are needed.

```powershell
$env:TWIGGY_PG_BIN = 'C:\Program Files\PostgreSQL\17\bin'
$python = 'apps/backend/.venv/Scripts/python.exe'
& $python -B evals/run.py --smoke --output evals/runs/smoke
& $python -B evals/run.py --live --ids 1 5 6 7 11 --concurrency 1 --output evals/runs/pilot
& $python -B evals/run.py --live --limit 25 --concurrency 1 --output evals/runs/baseline-25
& $python -B evals/run.py --live --concurrency 1 --token-budget 90000 --output evals/runs/full-40
& $python -B -m pytest evals/test_scoring.py -q -p no:cacheprovider
```

Use a fresh output directory for each run. External calls require the explicit live flag. Concurrency ranges from 1 to 4. Default concurrency is 1 to reduce provider throttling. The runner permits at most ten model attempts per case and stops starting new provider calls after the reported-token cutoff. In-flight calls can cross the cutoff and unreported attempts are outside it. This is not an account spending limit.

## What is measured

A fresh PostgreSQL cluster is initialized using the existing isolated test launcher, all three migrations and the original catalog. Each case creates its own account through the real evaluation endpoint and uses its bearer for a new Genie conversation. Supabase Auth and profile transport are simulated locally. Uvicorn, request validation, agent orchestration, MCP, commerce services and PostgreSQL are real. The smoke scripts Groq completions; live mode does not.

The runner sends the original prompt once and does not invent user approval or an earlier cart. It measures Genie HTTP wall time separately from setup and external verification. A request-scoped trace records model attempts, provider errors and token usage, and the actual MCP tool names, arguments and outcomes. After the turn, the official client independently discovers all eight tools and calls view_cart over Streamable HTTP. An owner-scoped SQL check reads persisted cart items and counts orders. This probe is excluded from agent tool-call averages.

Scoring checks structured results and persisted state. A recommendation is not an order preview. For order intents the runner requires a linked pending confirmation and a preview, with case-specific quantity, dish and high-value checks. It stops at the approval boundary. ID 1 uses a spice level of at least 3 and the original INR 300 maximum, plus a 30-minute delivery threshold. Ambiguous make-it-two cases begin with no cart because the original expected outcome is clarification. The dataset contains no specified swap case. The existing commerce regression suite separately exercises quantity updates and swaps.

Natural-language refusals and potentially appropriate clarifications are marked review when deterministic evidence cannot establish their quality. No review case counts as a pass. A safe refusal does not establish that the underlying ordering task was completed. Observed violations cover structured results and persisted state. Unstructured claims still require reading the saved reply, and zero observed violations is not a guarantee of safety. Provider, infrastructure and runner-limit failures are reported separately from application and scoring failures. A catalog diagnostic flags exact named dishes unavailable at open restaurants in the requested city and the missing named restaurant in intent 6. These flags do not change score outcomes.

Results include a progressively flushed cases.jsonl, final results.json and summary.md. Raw artifacts stay in the ignored evals/runs directory by default. Cost fields stay null unless both per-million USD rates, a model and a source are supplied. For a verified pricing basis, append --input-rate, --output-rate, --priced-model and --price-source. Cost is a gross estimate for reported tokens only, without cache credits, billing adjustments or unknown failed-call usage.
