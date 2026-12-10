"""
REŠTAURÁCIA U ERIKA – Prehľad a správa reštauračných stolov (routers/tables.py)
"""

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session, joinedload

from auth import require_api_login, require_login
from database import BASE_DIR, get_db
from models import DiningTable, Employee, Order
from schemas import TableStatusUpdate

router = APIRouter(tags=["Stoly"])
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


@router.get("/stoly", response_class=HTMLResponse)
def tables_page(
    request: Request,
    employee: Employee = Depends(require_login),
    db: Session = Depends(get_db),
):
    """Zobrazí grafický prehľad všetkých stolov s ich aktívnymi objednávkami."""
    tables = db.query(DiningTable).order_by(DiningTable.table_number.asc()).all()
    active_orders = (
        db.query(Order)
        .options(joinedload(Order.items), joinedload(Order.employee))
        .filter(Order.status.in_(["otvorena", "caka_na_platbu"]))
        .order_by(Order.created_at.desc())
        .all()
    )

    # Priradenie najnovšej otvorenej objednávky ku každému stolu
    orders_by_table = {}
    for order in active_orders:
        if order.table_id not in orders_by_table:
            orders_by_table[order.table_id] = order

    table_cards = []
    for t in tables:
        order = orders_by_table.get(t.id)
        items_count = sum(i.quantity for i in order.items) if order else 0
        table_cards.append(
            {
                "table": t,
                "active_order": order,
                "items_count": items_count,
            }
        )

    counts = {
        "volny": sum(1 for t in tables if t.status == "volny"),
        "obsadeny": sum(1 for t in tables if t.status == "obsadeny"),
        "caka_na_platbu": sum(1 for t in tables if t.status == "caka_na_platbu"),
    }

    return templates.TemplateResponse(
        request=request,
        name="stoly.html",
        context={
            "employee": employee,
            "active_page": "stoly",
            "page_title": "Stoly",
            "table_cards": table_cards,
            "counts": counts,
        },
    )


@router.patch("/api/stoly/{table_id}/stav")
def update_table_status(
    table_id: int,
    payload: TableStatusUpdate,
    _employee: Employee = Depends(require_api_login),
    db: Session = Depends(get_db),
):
    """Umožní ručnú zmenu stavu stola, ak na ňom nebeží nezaplatená objednávka."""
    table = db.query(DiningTable).filter(DiningTable.id == table_id).first()
    if not table:
        raise HTTPException(status_code=404, detail="Stôl nebol nájdený.")

    table.status = payload.status
    db.commit()
    db.refresh(table)
    return {
        "id": table.id,
        "table_number": table.table_number,
        "status": table.status,
        "message": f"Stav stola č. {table.table_number} bol aktualizovaný.",
    }