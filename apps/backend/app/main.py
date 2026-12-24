from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from .auth import AuthFailure, auth_error_response
from .routes.evaluation import router as evaluation_router
from .routes.profile import router as profile_router

app = FastAPI(title="Twiggy Genie")
app.add_exception_handler(AuthFailure, auth_error_response)
app.include_router(profile_router)
app.include_router(evaluation_router)


@app.middleware("http")
async def api_headers(request: Request, call_next):
    if not request.url.path.startswith("/api/"):
        return await call_next(request)
    if request.method in {"PUT", "POST"} and (
        int(request.headers.get("content-length", 0)) > 16384
        or len(await request.body()) > 16384
    ):
        response = JSONResponse({"code": "INVALID_REQUEST"}, status_code=413)
    else:
        response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    return response


@app.exception_handler(RequestValidationError)
async def invalid_request(request: Request, error: RequestValidationError):
    malformed = any(item["type"] == "json_invalid" for item in error.errors())
    if request.url.path == "/api/profile" and not malformed:
        return JSONResponse({"error": "Invalid profile"}, status_code=400)
    if request.url.path == "/api/eval/token" and not malformed:
        # FastAPI reports both an absent body and JSON null as missing input.
        if error.body is None and (await request.body()).strip() == b"null":
            return JSONResponse({"code": "INVALID_REQUEST"}, status_code=400)
        return JSONResponse({"error": "Invalid evaluation profile"}, status_code=400)
    return JSONResponse({"code": "INVALID_REQUEST"}, status_code=400)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
