"""Authentication gate.

Every route except `/login` depends on `require_session` (CLAUDE.md: check the
session first, before any business logic). An unauthenticated request to any screen
redirects to login.
"""
from fastapi import Depends, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import User

# Raised to short-circuit a handler and redirect to login. Caught by an exception
# handler registered in main.py so the redirect works from any dependency.
class NotAuthenticatedError(Exception):
    pass


def require_session(request: Request, db: Session = Depends(get_db)) -> User:
    """Return the logged-in user or trigger a redirect to /login."""
    user_id = request.session.get("user_id")
    if user_id is None:
        raise NotAuthenticatedError()
    user = db.get(User, user_id)
    if user is None:
        # Session points at a user that no longer exists; clear and bounce.
        request.session.clear()
        raise NotAuthenticatedError()
    return user


def login_redirect() -> RedirectResponse:
    return RedirectResponse(url="/login", status_code=303)
