from fastapi import FastAPI

from .auth import AuthFailure, auth_error_response

app = FastAPI(title="Twiggy Genie")
app.add_exception_handler(AuthFailure, auth_error_response)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
