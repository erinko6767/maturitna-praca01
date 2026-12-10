"""
REŠTAURÁCIA U ERIKA – Prihlasovanie a odhlasovanie zamestnancov (routers/auth.py)
"""

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from auth import (
    SESSION_COOKIE_NAME,
    SESSION_MAX_AGE_SECONDS,
    create_session_token,
    get_current_employee,
    verify_password,
)
from database import BASE_DIR, get_db
from models import Employee

router = APIRouter(tags=["Autentifikácia"])
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


@router.get("/login", response_class=HTMLResponse)
def login_page(
    request: Request,
    employee: Employee = Depends(get_current_employee),
):
    """Zobrazí prihlasovaciu stránku alebo presmeruje už prihláseného používateľa."""
    if employee:
        return RedirectResponse(url="/dashboard", status_code=303)
    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context={"error": None, "username": ""},
    )


@router.post("/login", response_class=HTMLResponse)
def login_submit(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    """Overí prihlasovacie údaje oproti tabuľke employees v SQLite."""
    clean_username = username.strip()
    employee = (
        db.query(Employee)
        .filter(Employee.username == clean_username, Employee.is_active.is_(True))
        .first()
    )

    if not employee or not verify_password(password, employee.password_hash):
        return templates.TemplateResponse(
            request=request,
            name="login.html",
            context={
                "error": "Nesprávne používateľské meno alebo heslo. Skúste to znova.",
                "username": clean_username,
            },
            status_code=401,
        )

    token = create_session_token(employee.id)
    response = RedirectResponse(url="/dashboard", status_code=303)
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        max_age=SESSION_MAX_AGE_SECONDS,
        httponly=True,
        samesite="lax",
    )
    return response


@router.get("/logout")
def logout():
    """Odhlási zamestnanca vymazaním cookie a presmeruje na prihlásenie."""
    response = RedirectResponse(url="/login", status_code=303)
    response.delete_cookie(key=SESSION_COOKIE_NAME)
    return response