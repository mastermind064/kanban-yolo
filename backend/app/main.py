from pathlib import Path
from secrets import compare_digest
from typing import Annotated

from fastapi import Cookie, Depends, FastAPI, HTTPException, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from .database import (
    BoardError,
    add_card,
    delete_card,
    get_or_create_board,
    initialize_database,
    move_card,
    rename_column,
    update_card,
)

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


class RenameColumnRequest(BaseModel):
    title: str


class AddCardRequest(BaseModel):
    columnId: str
    title: str
    details: str = ""


class UpdateCardRequest(BaseModel):
    title: str
    details: str


class MoveCardRequest(BaseModel):
    targetColumnId: str
    targetIndex: int


def require_username(
    pm_session: Annotated[str | None, Cookie(alias=SESSION_COOKIE)] = None,
) -> str:
    if pm_session != SESSION_TOKEN:
        raise HTTPException(status_code=401, detail="Sign in required")
    return MVP_USERNAME


def board_error(error: BoardError) -> HTTPException:
    return HTTPException(status_code=400, detail=str(error))


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/login")
def login(payload: LoginRequest, response: Response) -> dict[str, str | bool]:
    valid_username = compare_digest(payload.username, MVP_USERNAME)
    valid_password = compare_digest(payload.password, MVP_PASSWORD)
    if not valid_username or not valid_password:
        raise HTTPException(status_code=401, detail="Invalid username or password")

    initialize_database()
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


@app.get("/api/board")
def read_board(username: Annotated[str, Depends(require_username)]):
    return get_or_create_board(username)


@app.patch("/api/board/columns/{column_id}")
def rename_board_column(
    column_id: str,
    payload: RenameColumnRequest,
    username: Annotated[str, Depends(require_username)],
):
    try:
        return rename_column(column_id, payload.title, username)
    except BoardError as error:
        raise board_error(error) from error


@app.post("/api/board/cards")
def create_board_card(
    payload: AddCardRequest,
    username: Annotated[str, Depends(require_username)],
):
    try:
        return add_card(payload.columnId, payload.title, payload.details, username)
    except BoardError as error:
        raise board_error(error) from error


@app.patch("/api/board/cards/{card_id}")
def update_board_card(
    card_id: str,
    payload: UpdateCardRequest,
    username: Annotated[str, Depends(require_username)],
):
    try:
        return update_card(card_id, payload.title, payload.details, username)
    except BoardError as error:
        raise board_error(error) from error


@app.delete("/api/board/cards/{card_id}")
def delete_board_card(card_id: str, username: Annotated[str, Depends(require_username)]):
    try:
        return delete_card(card_id, username)
    except BoardError as error:
        raise board_error(error) from error


@app.post("/api/board/cards/{card_id}/move")
def move_board_card(
    card_id: str,
    payload: MoveCardRequest,
    username: Annotated[str, Depends(require_username)],
):
    try:
        return move_card(card_id, payload.targetColumnId, payload.targetIndex, username)
    except BoardError as error:
        raise board_error(error) from error


app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")
