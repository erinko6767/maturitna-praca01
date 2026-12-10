"""
REŠTAURÁCIA U ERIKA – Denný sumár objednávok a tržieb (routers/reports.py)
Počíta štatistiky priamo z SQLite databázy na základe aktuálneho dátumu.
"""

from datetime import datetime, time
from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session, joinedload

from auth import require_login
from database import BASE_DIR, get_db
from models import Employee, Order

router = APIRouter(tags=["Denný sumár"])
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


@router.get("/sumar", response_class=HTMLResponse)
def daily_summary_page(
    request: Request,
    employee: Employee = Depends(require_login),
    db: Session = Depends(get_db),
):
    """Vykreslí denný sumár všetkých objednávok za aktuálny deň."""
    now = datetime.now()
    day_start = datetime.combine(now.date(), time.min)
    day_end = datetime.combine(now.date(), time.max)

    today_orders = (
        db.query(Order)
        .options(
            joinedload(Order.table),
            joinedload(Order.employee),
            joinedload(Order.items),
        )
        .filter(Order.created_at >= day_start, Order.created_at <= day_end)
        .order_by(Order.created_at.desc())
        .all()
    )

    total_orders = len(today_orders)
    paid_orders = [o for o in today_orders if o.status == "zaplatena"]
    unpaid_orders = [o for o in today_orders if o.status != "zaplatena"]

    total_revenue = round(sum(o.total_amount for o in paid_orders), 2)
    unpaid_total = round(sum(o.total_amount for o in unpaid_orders), 2)
    cash_revenue = round(
        sum(o.total_amount for o in paid_orders if o.payment_method == "Hotovosť"), 2
    )
    card_revenue = round(
        sum(o.total_amount for o in paid_orders if o.payment_method == "Platobná karta"),
        2,
    )
    max_order_amount = max((o.total_amount for o in today_orders), default=1.0) or 1.0

    return templates.TemplateResponse(
        request=request,
        name="sumár.html",
        context={
            "employee": employee,
            "active_page": "sumar",
            "page_title": "Denný sumár",
            "today_str": now.strftime("%d.%m.%Y"),
            "orders": today_orders,
            "total_orders": total_orders,
            "paid_count": len(paid_orders),
            "unpaid_count": len(unpaid_orders),
            "total_revenue": total_revenue,
            "unpaid_total": unpaid_total,
            "cash_revenue": cash_revenue,
            "card_revenue": card_revenue,
            "max_order_amount": max_order_amount,
        },
    )