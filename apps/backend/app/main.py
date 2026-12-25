from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from .auth import AuthFailure, auth_error_response
from .database import DatabaseUnavailable, open_pool
from .food import CommerceError
from .mcp_server import create_server, router as mcp_router
from .routes.commerce import router as commerce_router
from .routes.evaluation import router as evaluation_router
from .routes.genie import router as genie_router
from .routes.genie_actions import router as genie_actions_router
from .routes.profile import router as profile_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    pool = await run_in_threadpool(open_pool)
    app.state.db_pool = pool
    try:
        app.state.mcp = create_server()
        async with app.state.mcp.session_manager.run():
            yield
    finally:
        app.state.db_pool = None
        if pool is not None:
            await run_in_threadpool(pool.close)


app = FastAPI(title="Twiggy Genie", lifespan=lifespan)
app.add_exception_handler(AuthFailure, auth_error_response)
app.include_router(profile_router)
app.include_router(evaluation_router)
app.include_router(commerce_router)
app.include_router(mcp_router)
app.include_router(genie_router)
app.include_router(genie_actions_router)


@app.exception_handler(CommerceError)
async def commerce_error(_: Request, error: CommerceError):
    return JSONResponse({"code": error.code}, status_code=error.status)


@app.exception_handler(DatabaseUnavailable)
async def database_unavailable(_: Request, error: DatabaseUnavailable):
    return JSONResponse({"code": "SERVICE_UNAVAILABLE"}, status_code=503)


@app.middleware("http")
async def api_headers(request: Request, call_next):
    if request.url.path == "/mcp":
        # FastMCP owns JSON-RPC parsing, body limits and transport headers.
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        return response
    if not request.url.path.startswith("/api/"):
        return await call_next(request)
    if request.method in {"PUT", "POST", "PATCH"} and (
        int(request.headers.get("content-length", 0)) > 16384
        or len(await request.body()) > 16384
    ):
        response = JSONResponse({"code": "INVALID_REQUEST"}, status_code=413)
    elif (request.method in {"PUT", "POST", "PATCH"}
          and request.headers.get("content-type", "").split(";")[0].strip().lower() == "application/json"
          and (payload := await request.body()) and not payload.lstrip().startswith((b"{", b"["))):
        # Express's strict JSON parser rejects scalars before authentication.
        response = JSONResponse({"code": "INVALID_REQUEST"}, status_code=400)
    else:
        response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    return response


@app.exception_handler(RequestValidationError)
async def invalid_request(request: Request, error: RequestValidationError):
    malformed = any(item["type"] == "json_invalid" for item in error.errors())
    if request.url.path.startswith("/api/orders") and not malformed:
        return JSONResponse({"code": "INVALID_INPUT"}, status_code=400)
    if request.url.path == "/api/profile" and not malformed:
        return JSONResponse({"error": "Invalid profile"}, status_code=400)
    if request.url.path == "/api/eval/token" and not malformed:
        return JSONResponse({"error": "Invalid evaluation profile"}, status_code=400)
    return JSONResponse({"code": "INVALID_REQUEST"}, status_code=400)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
