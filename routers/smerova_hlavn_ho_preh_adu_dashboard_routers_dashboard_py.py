"""
REŠTAURÁCIA U ERIKA – Hlavný dashboard so živými štatistikami (routers/dashboard.py)
"""

from datetime import datetime, time
from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session, joinedload

from auth import require_login
from database import BASE_DIR, get_db
from models import DiningTable, Employee, Order

router = APIRouter(tags=["Dashboard"])
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


@router.get("/")
def root_redirect():
    """Hlavná adresa presmeruje na dashboard (neprihlásený prejde na /login)."""
    return RedirectResponse(url="/dashboard", status_code=303)


@router.get("/dashboard", response_class=HTMLResponse)
def dashboard_page(
    request: Request,
    employee: Employee = Depends(require_login),
    db: Session = Depends(get_db),
):
    """Vypočíta dnešné štatistiky z SQLite databázy a vykreslí dashboard."""
    now = datetime.now()
    day_start = datetime.combine(now.date(), time.min)
    day_end = datetime.combine(now.date(), time.max)

    today_orders = (
        db.query(Order)
        .filter(Order.created_at >= day_start, Order.created_at <= day_end)
        .all()
    )

    today_orders_count = len(today_orders)
    today_revenue = round(
        sum(o.total_amount for o in today_orders if o.status == "zaplatena"), 2
    )
    open_orders_amount = round(
        sum(o.total_amount for o in today_orders if o.status in ("otvorena", "caka_na_platbu")),
        2,
    )

    all_tables = db.query(DiningTable).order_by(DiningTable.table_number.asc()).all()
    free_tables_count = sum(1 for t in all_tables if t.status == "volny")
    occupied_tables_count = sum(
        1 for t in all_tables if t.status in ("obsadeny", "caka_na_platbu")
    )

    recent_orders = (
        db.query(Order)
        .options(joinedload(Order.table), joinedload(Order.employee))
        .order_by(Order.created_at.desc())
        .limit(8)
        .all()
    )

    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={
            "employee": employee,
            "active_page": "dashboard",
            "page_title": "Prehľad",
            "today_orders_count": today_orders_count,
            "today_revenue": today_revenue,
            "open_orders_amount": open_orders_amount,
            "occupied_tables_count": occupied_tables_count,
            "free_tables_count": free_tables_count,
            "total_tables_count": len(all_tables),
            "tables": all_tables,
            "recent_orders": recent_orders,
            "current_date_str": now.strftime("%d.%m.%Y"),
        },
    )