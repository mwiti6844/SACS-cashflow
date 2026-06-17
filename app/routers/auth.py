"""Login / logout. `/login` is the only public route."""
from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import User
from app.security import verify_password
from app.templating import templates

router = APIRouter()


@router.get("/login")
def login_form(request: Request, error: str | None = None):
    # Already authenticated → straight to the client list.
    if request.session.get("user_id") is not None:
        return RedirectResponse(url="/clients", status_code=303)
    return templates.TemplateResponse(
        "login.html", {"request": request, "error": error}
    )


@router.post("/login")
def login_submit(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.email == email.strip().lower()).first()
    if user is None or not verify_password(password, user.password_hash):
        # Generic message — don't leak which field was wrong (security.md).
        return templates.TemplateResponse(
            "login.html",
            {"request": request, "error": "Invalid email or password."},
            status_code=401,
        )
    request.session["user_id"] = user.id
    return RedirectResponse(url="/clients", status_code=303)


@router.post("/logout")
def logout(request: Request):
    request.session.clear()
    return RedirectResponse(url="/login", status_code=303)
