"""
REŠTAURÁCIA U ERIKA – Pokladničný systém, objednávky a bločky (routers/orders.py)
Zabezpečuje kompletný životný cyklus objednávky:
    vytvorenie/úprava -> uzavretie účtu (čaká na platbu) -> zaplatenie -> bloček -> uvoľnenie stola.
"""

from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session, joinedload

from auth import require_api_login, require_login
from database import BASE_DIR, get_db
from models import DiningTable, Employee, MenuItem, Order, OrderItem
from schemas import OrderPayRequest, OrderSaveRequest, VALID_CATEGORIES

router = APIRouter(tags=["Pokladňa a objednávky"])
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


def _generate_order_number(db: Session) -> str:
    """Vygeneruje jedinečné číslo objednávky v tvare UE-RRRRMMDD-XXXX."""
    today_prefix = datetime.now().strftime("UE-%Y%m%d-")
    latest = (
        db.query(Order)
        .filter(Order.order_number.like(f"{today_prefix}%"))
        .order_by(Order.id.desc())
        .first()
    )
    next_seq = 1
    if latest:
        try:
            next_seq = int(latest.order_number.split("-")[-1]) + 1
        except ValueError:
            next_seq = latest.id + 1
    return f"{today_prefix}{next_seq:04d}"


def _serialize_order(order: Order) -> dict:
    """Prevedie ORM objekt objednávky na JSON odpoveď pre frontend pokladne."""
    return {
        "id": order.id,
        "order_number": order.order_number,
        "table_id": order.table_id,
        "table_number": order.table.table_number if order.table else None,
        "employee_name": order.employee.full_name if order.employee else "",
        "status": order.status,
        "payment_method": order.payment_method,
        "total_amount": round(order.total_amount, 2),
        "note": order.note or "",
        "created_at": order.created_at.strftime("%d.%m.%Y %H:%M"),
        "items": [
            {
                "id": item.id,
                "menu_item_id": item.menu_item_id,
                "name": item.item_name,
                "unit_price": round(item.unit_price, 2),
                "quantity": item.quantity,
                "subtotal": round(item.subtotal, 2),
            }
            for item in order.items
        ],
    }


@router.get("/pokladna", response_class=HTMLResponse)
def pos_page(
    request: Request,
    table_id: Optional[int] = Query(default=None),
    add_item: Optional[int] = Query(default=None),
    qty: int = Query(default=1, ge=1, le=99),
    employee: Employee = Depends(require_login),
    db: Session = Depends(get_db),
):
    """Vykreslí hlavnú pokladničnú obrazovku (POS)."""
    tables = db.query(DiningTable).order_by(DiningTable.table_number.asc()).all()
    menu_items = (
        db.query(MenuItem)
        .filter(MenuItem.is_available.is_(True))
        .order_by(MenuItem.category.asc(), MenuItem.name.asc())
        .all()
    )
    selected_table_id = table_id or (tables[0].id if tables else None)

    return templates.TemplateResponse(
        request=request,
        name="pokladna.html",
        context={
            "employee": employee,
            "active_page": "pokladna",
            "page_title": "Pokladňa",
            "tables": tables,
            "menu_items": menu_items,
            "categories": VALID_CATEGORIES,
            "selected_table_id": selected_table_id,
            "preload_item_id": add_item,
            "preload_qty": qty,
        },
    )


@router.get("/api/objednavky/stol/{table_id}")
def get_active_order_for_table(
    table_id: int,
    _employee: Employee = Depends(require_api_login),
    db: Session = Depends(get_db),
):
    """Načíta aktívnu (nezaplatenú) objednávku pre zvolený stôl."""
    table = db.query(DiningTable).filter(DiningTable.id == table_id).first()
    if not table:
        raise HTTPException(status_code=404, detail="Stôl nebol nájdený.")

    order = (
        db.query(Order)
        .options(
            joinedload(Order.items),
            joinedload(Order.table),
            joinedload(Order.employee),
        )
        .filter(
            Order.table_id == table_id,
            Order.status.in_(["otvorena", "caka_na_platbu"]),
        )
        .order_by(Order.created_at.desc())
        .first()
    )

    return {
        "table": {
            "id": table.id,
            "table_number": table.table_number,
            "name": table.name,
            "capacity": table.capacity,
            "status": table.status,
        },
        "order": _serialize_order(order) if order else None,
    }


@router.post("/api/objednavky/ulozit")
def save_or_update_order(
    payload: OrderSaveRequest,
    employee: Employee = Depends(require_api_login),
    db: Session = Depends(get_db),
):
    """
    Vytvorí novú objednávku alebo aktualizuje existujúcu aktívnu objednávku
    pre daný stôl, vypočíta celkovú sumu a nastaví stôl ako obsadený.
    """
    table = db.query(DiningTable).filter(DiningTable.id == payload.table_id).first()
    if not table:
        raise HTTPException(status_code=404, detail="Zvolený stôl neexistuje.")

    # Overenie existencie položiek z menu
    menu_ids = [item.menu_item_id for item in payload.items]
    menu_map = {
        m.id: m
        for m in db.query(MenuItem).filter(MenuItem.id.in_(menu_ids)).all()
    }
    if len(menu_map) != len(set(menu_ids)):
        raise HTTPException(
            status_code=400,
            detail="Niektorá zo zvolených položiek už v jedálnom lístku neexistuje.",
        )

    # Nájdenie aktívnej objednávky pre stôl alebo vytvorenie novej
    order = (
        db.query(Order)
        .options(joinedload(Order.items))
        .filter(
            Order.table_id == table.id,
            Order.status.in_(["otvorena", "caka_na_platbu"]),
        )
        .order_by(Order.created_at.desc())
        .first()
    )

    created_new = False
    if not order:
        created_new = True
        order = Order(
            order_number=_generate_order_number(db),
            table_id=table.id,
            employee_id=employee.id,
            status="otvorena",
            note=payload.note or "",
            total_amount=0.0,
        )
        db.add(order)
        db.flush()
    else:
        order.note = payload.note or ""
        order.items.clear()
        db.flush()

    total_amount = 0.0
    for item_in in payload.items:
        menu_item = menu_map[item_in.menu_item_id]
        line_subtotal = round(menu_item.price * item_in.quantity, 2)
        total_amount = round(total_amount + line_subtotal, 2)
        db.add(
            OrderItem(
                order_id=order.id,
                menu_item_id=menu_item.id,
                item_name=menu_item.name,
                unit_price=round(menu_item.price, 2),
                quantity=item_in.quantity,
                subtotal=line_subtotal,
            )
        )

    order.total_amount = total_amount
    if order.status != "caka_na_platbu":
        table.status = "obsadeny"

    db.commit()
    db.refresh(order)

    order = (
        db.query(Order)
        .options(
            joinedload(Order.items),
            joinedload(Order.table),
            joinedload(Order.employee),
        )
        .filter(Order.id == order.id)
        .first()
    )

    return {
        "message": (
            f"Objednávka {order.order_number} bola vytvorená."
            if created_new
            else f"Objednávka {order.order_number} bola aktualizovaná."
        ),
        "order": _serialize_order(order),
        "table_status": table.status,
    }


@router.post("/api/objednavky/{order_id}/uzavriet")
def close_order_account(
    order_id: int,
    _employee: Employee = Depends(require_api_login),
    db: Session = Depends(get_db),
):
    """Uzavrie účet – označí objednávku aj stôl ako „Čaká na zaplatenie“ (oranžová)."""
    order = (
        db.query(Order)
        .options(joinedload(Order.table), joinedload(Order.items), joinedload(Order.employee))
        .filter(Order.id == order_id)
        .first()
    )
    if not order:
        raise HTTPException(status_code=404, detail="Objednávka nebola nájdená.")
    if order.status == "zaplatena":
        raise HTTPException(status_code=400, detail="Objednávka je už zaplatená.")

    order.status = "caka_na_platbu"
    if order.table:
        order.table.status = "caka_na_platbu"

    db.commit()
    return {
        "message": f"Účet k objednávke {order.order_number} bol uzavretý – čaká na zaplatenie.",
        "order": _serialize_order(order),
        "table_status": "caka_na_platbu",
    }


@router.post("/api/objednavky/{order_id}/zaplatit")
def pay_order(
    order_id: int,
    payload: OrderPayRequest,
    _employee: Employee = Depends(require_api_login),
    db: Session = Depends(get_db),
):
    """Označí objednávku ako zaplatenú, uvoľní stôl a vráti odkaz na bloček."""
    order = (
        db.query(Order)
        .options(joinedload(Order.table), joinedload(Order.items))
        .filter(Order.id == order_id)
        .first()
    )
    if not order:
        raise HTTPException(status_code=404, detail="Objednávka nebola nájdená.")
    if order.status == "zaplatena":
        return {
            "message": "Objednávka už bola zaplatená.",
            "receipt_url": f"/blocek/{order.id}",
        }
    if not order.items:
        raise HTTPException(status_code=400, detail="Nie je možné zaplatiť prázdnu objednávku.")

    order.status = "zaplatena"
    order.payment_method = payload.payment_method
    order.paid_at = datetime.now()
    if order.table:
        order.table.status = "volny"

    db.commit()
    return {
        "message": f"Objednávka {order.order_number} bola zaplatená. Stôl je opäť voľný.",
        "receipt_url": f"/blocek/{order.id}",
    }


@router.delete("/api/objednavky/{order_id}")
def cancel_order(
    order_id: int,
    _employee: Employee = Depends(require_api_login),
    db: Session = Depends(get_db),
):
    """Stornuje nezaplatenú objednávku a uvoľní stôl."""
    order = (
        db.query(Order)
        .options(joinedload(Order.table))
        .filter(Order.id == order_id)
        .first()
    )
    if not order:
        raise HTTPException(status_code=404, detail="Objednávka nebola nájdená.")
    if order.status == "zaplatena":
        raise HTTPException(status_code=400, detail="Zaplatenú objednávku nie je možné stornovať.")

    if order.table:
        order.table.status = "volny"
    db.delete(order)
    db.commit()
    return {"message": "Objednávka bola stornovaná a stôl bol uvoľnený."}


@router.get("/blocek/{order_id}", response_class=HTMLResponse)
def receipt_page(
    order_id: int,
    request: Request,
    employee: Employee = Depends(require_login),
    db: Session = Depends(get_db),
):
    """Zobrazí demonštračný pokladničný doklad (bloček) pripravený na tlač."""
    order = (
        db.query(Order)
        .options(
            joinedload(Order.items),
            joinedload(Order.table),
            joinedload(Order.employee),
        )
        .filter(Order.id == order_id)
        .first()
    )
    if not order:
        raise HTTPException(status_code=404, detail="Pokladničný doklad nebol nájdený.")

    return templates.TemplateResponse(
        request=request,
        name="blocek.html",
        context={
            "employee": employee,
            "order": order,
            "active_page": "pokladna",
            "page_title": f"Bloček {order.order_number}",
        },
    )