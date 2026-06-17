"""FastAPI application entry point.

Wires the session middleware, static files, Jinja2 templates, database
initialization, and account seeding. Routers are included as each milestone adds
them.
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware

from app.config import PDF_DIR, SESSION_SECRET
from app.db import init_db
from app.deps import NotAuthenticatedError, login_redirect


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    # Seed the team accounts (idempotent). Imported lazily so init_db runs first.
    from app.seed import run as seed_run

    seed_run()
    PDF_DIR.mkdir(parents=True, exist_ok=True)
    yield


app = FastAPI(title="SACS Portal", lifespan=lifespan)
app.add_middleware(SessionMiddleware, secret_key=SESSION_SECRET)


@app.exception_handler(NotAuthenticatedError)
async def _not_authenticated(request: Request, exc: NotAuthenticatedError):
    # Any unauthenticated request to any screen redirects to login (frontend.md).
    return login_redirect()


@app.get("/")
def root(request: Request):
    dest = "/clients" if request.session.get("user_id") else "/login"
    return RedirectResponse(url=dest, status_code=303)

app.mount(
    "/static",
    StaticFiles(directory="app/static"),
    name="static",
)

# Routers (each gated by require_session except auth's public login).
from app.routers import auth, clients, reports  # noqa: E402

app.include_router(auth.router)
app.include_router(clients.router)
app.include_router(reports.router)
