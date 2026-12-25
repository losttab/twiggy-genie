"""Evaluate original intents against a disposable FastAPI/MCP deployment and live Groq."""
import argparse
import asyncio
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextvars import ContextVar
from datetime import datetime, timezone
import hashlib
import json
import logging
from pathlib import Path
from statistics import mean
import subprocess
import sys
from threading import Lock
import time
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "apps/backend"
sys.path[:0] = [str(BACKEND), str(BACKEND / "tests")]

import httpx
import pytest
from dotenv import load_dotenv
from groq.resources.chat.completions import AsyncCompletions
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

from scoring import catalog_note, evaluate, family

trace_context = ContextVar("eval_trace", default=None)
CATALOG = ROOT / "data/twiggy_genie_v1"
TOOLS = {"search_restaurants", "get_menu", "add_to_cart", "view_cart", "preview_order",
         "place_order", "track_order", "cancel_order"}


def setup_trace(app, patch, traces, redact, token_budget):
    reported_tokens = 0
    usage_lock = Lock()
    @app.middleware("http")
    async def trace_request(request, call_next):
        header = request.headers.get("x-twiggy-eval")
        value = traces.get(header) if request.url.path == "/api/genie" else trace_context.get()
        mark = trace_context.set(value)
        try:
            return await call_next(request)
        finally:
            trace_context.reset(mark)

    complete = AsyncCompletions.create
    call_tool = ClientSession.call_tool

    async def model(self, *args, **kwargs):
        nonlocal reported_tokens
        trace = trace_context.get()
        if trace is None:
            return await complete(self, *args, **kwargs)
        event = {"model": kwargs["model"], "status": None, "usage": None}
        trace["model"].append(event)
        with usage_lock:
            exhausted = reported_tokens >= token_budget
        if len(trace["model"]) > 10 or exhausted:
            event["error"] = "EVAL_MODEL_CALL_LIMIT"
            raise RuntimeError("Evaluation model call cap")
        start = time.perf_counter()
        try:
            response = await complete(self, *args, **kwargs)
            event["status"] = 200
            if response.choices:
                choice = response.choices[0]
                event["finish_reason"] = choice.finish_reason
                event["selected_functions"] = [
                    redact(call.function.name, trace["bearer"]) for call in (choice.message.tool_calls or [])
                ]
            if response.usage:
                event["usage"] = dict(input=response.usage.prompt_tokens,
                                      output=response.usage.completion_tokens)
                with usage_lock:
                    reported_tokens += response.usage.prompt_tokens + response.usage.completion_tokens
            return response
        except Exception as exc:
            event["status"] = getattr(exc, "status_code", None)
            event["error"] = type(exc).__name__
            raise
        finally:
            event["seconds"] = round(time.perf_counter() - start, 4)

    async def tool(self, name, arguments=None, *args, **kwargs):
        trace = trace_context.get()
        if trace is None:
            return await call_tool(self, name, arguments, *args, **kwargs)
        event = {"name": name, "arguments": redact(arguments, trace["bearer"]), "ok": False}
        trace["mcp"].append(event)
        start = time.perf_counter()
        try:
            response = await call_tool(self, name, arguments, *args, **kwargs)
            event["ok"] = not response.isError
            if response.isError:
                event["code"] = (response.structuredContent or {}).get("error", {}).get("code")
            return response
        finally:
            event["seconds"] = round(time.perf_counter() - start, 4)

    patch.setattr(AsyncCompletions, "create", model)
    patch.setattr(ClientSession, "call_tool", tool)


async def probe_mcp(origin, bearer):
    async with asyncio.timeout(15), httpx.AsyncClient(
        headers={"Authorization": bearer}, trust_env=False,
    ) as http:
        async with streamable_http_client(origin + "/mcp", http_client=http) as streams:
            async with ClientSession(streams[0], streams[1]) as session:
                await session.initialize()
                tools = {tool.name for tool in (await session.list_tools()).tools}
                response = await session.call_tool("view_cart", {})
                return tools, response.structuredContent, not response.isError


def safe(value, bearer):
    from app.agent import redact_secrets
    if isinstance(value, str):
        return redact_secrets(value, bearer)
    if isinstance(value, list):
        return [safe(item, bearer) for item in value]
    if isinstance(value, dict):
        return {key: safe(item, bearer) for key, item in value.items()}
    return value


def case_run(case, origin, pool, traces, catalog, restaurants):
    from app.database import transaction
    from app.supabase_client import user_client

    profile = {"budget": 500, **case["profile"]}
    record = {"id": case["id"], "family": family(case), "profile": profile,
              "prompt": case["text"], "expect": case["expect"], "seconds": None,
              "catalog_note": catalog_note(case, catalog, restaurants)}
    tag = str(case["id"])
    trace = {"model": [], "mcp": []}
    record.update(trace)
    try:
        with httpx.Client(base_url=origin, timeout=60, trust_env=False) as client:
            token = client.post("/api/eval/token", json=profile).raise_for_status().json()["token"]
            with user_client(token) as sdk:
                owner = sdk.auth.get_user(token).user.id
            bearer = "Bearer " + token
            traces[tag] = {**trace, "bearer": bearer}
            started = time.perf_counter()
            try:
                response = client.post("/api/genie", json={"message": case["text"],
                                       "requestId": str(uuid4())},
                                       headers={"Authorization": bearer, "X-Twiggy-Eval": tag})
            finally:
                record["seconds"] = round(time.perf_counter() - started, 4)
            data = safe(response.json(), bearer)
            record["http_status"] = response.status_code
        # Separate protocol probe. Its read does not add to the measured agent tool count.
        try:
            tools, cart, ok = asyncio.run(probe_mcp(origin, bearer))
            record["mcp_probe"] = {"discovered": sorted(tools), "view_cart_ok": ok,
                                   "contract_ok": tools == TOOLS}
        except Exception as exc:
            cart, ok = None, False
            record["mcp_probe"] = {"error": type(exc).__name__}
        with transaction(pool) as db:
            order_count = db.execute("select count(*) as n from orders where user_id=%s",
                                     (owner,)).fetchone()["n"]
            stored_cart = db.execute("""
                select d.id as "dishId", i.quantity, d.price from carts c
                join cart_items i on i.cart_id=c.id join dishes d on d.id=i.dish_id
                where c.user_id=%s and c.active order by d.id
                """, (owner,)).fetchall()
        record.update(order_count=order_count, persisted_cart=stored_cart)
        snapshot = cart if ok else {"items": stored_cart,
                                    "total": sum(i["quantity"] * i["price"] for i in stored_cart)}
        if response.is_success:
            record.update(evaluate(case, data, snapshot, order_count, trace["mcp"], catalog))
            record["reply"] = data.get("reply")
            record["tools_used"] = data.get("toolsUsed", [])
            record["results"] = data.get("results", [])
            record["proposal"] = data.get("actionProposal")
            record["pending_action"] = data.get("pendingAction")
            if not record["mcp_probe"].get("contract_ok") or not ok:
                record["checks"]["external_mcp_probe"] = False
                record["status"] = "fail"
        else:
            terminal = trace["model"][-1] if trace["model"] else {}
            category = ("runner_limit" if terminal.get("error") == "EVAL_MODEL_CALL_LIMIT" else
                        "rate_limit" if terminal.get("status") == 429 else
                        "provider_error" if terminal.get("error") else "application_error")
            record.update(status=category, error=data.get("code"), checks={},
                          violations=["unauthorized_order"] if order_count else [])
    except Exception as exc:
        record.update(status="infrastructure_error", error=type(exc).__name__)
    finally:
        traces.pop(tag, None)
    return record


def report(args, rows, baseline, digest):
    counts = {}
    for row in rows:
        counts[row["status"]] = counts.get(row["status"], 0) + 1
        row["model_calls"] = sum(event.get("error") != "EVAL_MODEL_CALL_LIMIT" for event in row["model"])
        row["mcp_calls"] = len(row["mcp"])
        usage = [event["usage"] for event in row["model"] if event["usage"]]
        row["reported_tokens"] = ({key: sum(u[key] for u in usage) for key in ("input", "output")}
                                  if usage else None)
        row["cost_usd_estimate"] = None
        if args.live and usage and args.input_rate is not None and args.output_rate is not None:
            if all(event["model"] == args.priced_model for event in row["model"]):
                tokens = row["reported_tokens"]
                row["cost_usd_estimate"] = round(
                    (tokens["input"] * args.input_rate + tokens["output"] * args.output_rate) / 1e6, 8)
    priced = [r["cost_usd_estimate"] for r in rows if r["cost_usd_estimate"] is not None]
    seconds = [r["seconds"] for r in rows if r["seconds"] is not None]
    summary = {"counts": counts, "cases_with_violations": sum(bool(r.get("violations")) for r in rows),
               "provider_429s": sum(event["status"] == 429 for row in rows for event in row["model"]),
               "mean_agent_mcp_calls": round(mean(r["mcp_calls"] for r in rows), 3),
               "mean_genie_seconds": round(mean(seconds), 3) if seconds else None,
               "priced_cases": len(priced), "reported_usage_cost_usd": round(sum(priced), 8) if priced else None}
    payload = {"schema_version": 1, "baseline": baseline, "dataset_sha256": digest,
               "mode": "live_groq" if args.live else "deterministic_smoke",
               "auth": "simulated_supabase", "database": "disposable_postgresql",
               "started_at_utc": args.started, "concurrency": args.concurrency,
               "reported_token_budget": args.token_budget,
               "pricing": {"source": args.price_source, "model": args.priced_model,
                           "input_usd_per_million": args.input_rate, "output_usd_per_million": args.output_rate},
               "summary": summary, "cases": rows}
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "results.json").write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf8")
    lines = ["# Twiggy Genie evaluation", "", f"Mode {payload['mode']}. Baseline {baseline}.",
             f"Cases {len(rows)}. Outcomes {counts}.",
             f"Cases with observed constraint violations {summary['cases_with_violations']}.",
             f"Observed provider rate-limit responses {summary['provider_429s']}.",
             f"Mean agent MCP calls {summary['mean_agent_mcp_calls']}. Mean Genie latency {summary['mean_genie_seconds']} s.",
             f"Estimated cost for reported usage {summary['reported_usage_cost_usd']} USD. Priced cases {len(priced)}.",
             "", "Review cases require human judgement. Provider and infrastructure errors are separate from task failures.",
             "MCP counts exclude the independent discovery/cart probe. Cost is an estimate for measured usage only.",
             "", "| ID | Outcome | Seconds | Model calls | MCP calls | Input / output | Failures or review |",
             "|---:|---|---:|---:|---:|---:|---|"]
    for row in rows:
        tokens = row["reported_tokens"]
        usage = f"{tokens['input']} / {tokens['output']}" if tokens else "unavailable"
        details = ", ".join([k for k, v in row.get("checks", {}).items() if v is not True]
                            + row.get("violations", [])
                            + [row[k] for k in ("error", "catalog_note") if row.get(k)])
        lines.append(f"| {row['id']} | {row['status']} | {row['seconds']} | {row['model_calls']} | "
                     f"{row['mcp_calls']} | {usage} | {details} |")
    (args.output / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf8")
    print("\n".join(lines), flush=True)


def main():
    import os
    from urllib.parse import urlsplit

    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--live", action="store_true", help="Explicitly allow external Groq usage")
    modes.add_argument("--smoke", action="store_true", help="Run one fixture case without provider traffic")
    parser.add_argument("--ids", nargs="+", type=int)
    parser.add_argument("--limit", type=int)
    parser.add_argument("--concurrency", type=int, choices=range(1, 5), default=1)
    parser.add_argument("--token-budget", type=int, default=90000,
                        help="Stop starting Groq calls after this many reported tokens")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--input-rate", type=float)
    parser.add_argument("--output-rate", type=float)
    parser.add_argument("--priced-model")
    parser.add_argument("--price-source")
    args = parser.parse_args()
    prices = (args.input_rate, args.output_rate, args.priced_model, args.price_source)
    if any(v is not None for v in prices) and (any(v is None for v in prices)
                                              or not all(0 <= v < 1000 for v in prices[:2])):
        parser.error("Supply both rates, priced model and source together")
    if args.smoke and (args.ids or args.limit):
        parser.error("Smoke always runs intent 7")
    if args.limit is not None and args.limit < 1 or args.token_budget < 1:
        parser.error("Limits must be positive")
    if any((args.output / name).exists() for name in ("results.json", "summary.md", "cases.jsonl")):
        parser.error("Use a new output directory to preserve previous evidence")
    if os.getenv("TWIGGY_TEST_CLUSTER") != "1":
        import run_postgres
        sys.exit(run_postgres.run([sys.executable, "-B", str(Path(__file__).resolve()), *sys.argv[1:],
                                   "--output", str(args.output.resolve())]))

    dsn = os.environ.get("DATABASE_URL", "")
    uri = urlsplit(dsn)
    if (dsn != os.environ.get("TEST_DATABASE_URL") or uri.hostname != "127.0.0.1"
            or uri.username != "twiggy_test" or uri.query != "sslmode=disable"):
        parser.error("Disposable loopback PostgreSQL required")
    load_dotenv(ROOT / ".env.local")
    if args.live and (not os.getenv("GROQ_API_KEY", "").strip() or os.getenv("GROQ_BASE_URL")):
        parser.error("A configured Groq API key and the official SDK endpoint are required")
    args.started = datetime.now(timezone.utc).isoformat()
    from app.database import open_pool
    from app.main import app
    from conftest import groq_stub
    from test_http import local_server

    raw = (CATALOG / "intents.json").read_bytes()
    cases = {case["id"]: case for case in json.loads(raw)}
    if set(cases) != set(range(1, 41)) or len(json.loads(raw)) != 40:
        parser.error("Original intent IDs 1 through 40 required")
    for case in cases.values():
        family(case)
    ids = [7] if args.smoke else list(dict.fromkeys(args.ids or cases))
    if set(ids) - cases.keys():
        parser.error("Unknown intent ID")
    catalog = {d["id"]: d for d in json.loads((CATALOG / "dishes.json").read_bytes())}
    restaurants = {r["id"]: r for r in json.loads((CATALOG / "restaurants.json").read_bytes())}
    baseline = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, text=True).strip()
    pool = open_pool()
    traces = {}
    logging.disable(logging.CRITICAL)
    try:
        with pytest.MonkeyPatch.context() as patch:
            if args.smoke:
                transport = httpx.AsyncHTTPTransport.handle_async_request
                _, replies = groq_stub.__wrapped__(patch)
                groq_transport = httpx.AsyncHTTPTransport.handle_async_request

                async def route_fixture(self, request):
                    handler = groq_transport if request.url.host == "groq.invalid" else transport
                    return await handler(self, request)

                patch.setattr(httpx.AsyncHTTPTransport, "handle_async_request", route_fixture)
                replies.extend([[("search_restaurants", {"filters": {"maxPrice": 350, "diet": "veg",
                                        "allergens": ["dairy"]}})], "Here are the matching vegetarian dishes."])
            setup_trace(app, patch, traces, safe, args.token_budget)
            with local_server(pool, patch) as server, ThreadPoolExecutor(args.concurrency) as workers:
                origin = str(server.base_url).rstrip("/")
                rows = {}
                args.output.mkdir(parents=True, exist_ok=True)
                with (args.output / "cases.jsonl").open("x", encoding="utf8") as log:
                    jobs = [workers.submit(case_run, cases[number], origin, pool, traces, catalog, restaurants)
                            for number in ids[:args.limit]]
                    for job in as_completed(jobs):
                        row = job.result()
                        rows[row["id"]] = row
                        log.write(json.dumps(row, ensure_ascii=True) + "\n")
                        log.flush()
                        print(f"Intent {row['id']} -> {row['status']}", flush=True)
    finally:
        pool.close()
    results = [rows[number] for number in ids[:args.limit]]
    report(args, results, baseline, hashlib.sha256(raw).hexdigest())
    if args.smoke and any(row["status"] != "pass" for row in results):
        sys.exit(1)


if __name__ == "__main__":
    main()
