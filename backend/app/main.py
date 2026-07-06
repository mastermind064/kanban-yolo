from pathlib import Path
from secrets import compare_digest
from typing import Annotated

from fastapi import Cookie, FastAPI, HTTPException, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

app = FastAPI(title="Project Management MVP")

PROJECT_ROOT = Path(__file__).resolve().parents[2]
FRONTEND_OUT_DIR = PROJECT_ROOT / "frontend" / "out"
FALLBACK_STATIC_DIR = Path(__file__).resolve().parents[1] / "static"
STATIC_DIR = FRONTEND_OUT_DIR if FRONTEND_OUT_DIR.exists() else FALLBACK_STATIC_DIR
SESSION_COOKIE = "pm_session"
SESSION_TOKEN = "user-session"
MVP_USERNAME = "user"
MVP_PASSWORD = "password"


class LoginRequest(BaseModel):
    username: str
    password: str


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/login")
def login(payload: LoginRequest, response: Response) -> dict[str, str | bool]:
    valid_username = compare_digest(payload.username, MVP_USERNAME)
    valid_password = compare_digest(payload.password, MVP_PASSWORD)
    if not valid_username or not valid_password:
        raise HTTPException(status_code=401, detail="Invalid username or password")

    response.set_cookie(
        key=SESSION_COOKIE,
        value=SESSION_TOKEN,
        httponly=True,
        samesite="lax",
    )
    return {"authenticated": True, "username": MVP_USERNAME}


@app.post("/api/logout")
def logout(response: Response) -> dict[str, bool]:
    response.delete_cookie(SESSION_COOKIE)
    return {"authenticated": False}


@app.get("/api/session")
def session(
    pm_session: Annotated[str | None, Cookie(alias=SESSION_COOKIE)] = None,
) -> dict[str, str | bool]:
    if pm_session == SESSION_TOKEN:
        return {"authenticated": True, "username": MVP_USERNAME}
    return {"authenticated": False}


app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")
