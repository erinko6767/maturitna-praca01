"""
REŠTAURÁCIA U ERIKA – Jedálny a nápojový lístok + CRUD API (routers/menu.py)
"""

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from auth import require_api_login, require_login
from database import BASE_DIR, get_db
from models import DiningTable, Employee, MenuItem
from schemas import MenuItemCreate, MenuItemUpdate, VALID_CATEGORIES

router = APIRouter(tags=["Jedálny lístok"])
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

DEFAULT_CATEGORY_IMAGES = {
    "Polievky": "/static/images/polievka.svg",
    "Hlavné jedlá": "/static/images/hlavne.svg",
    "Pizza": "/static/images/pizza.svg",
    "Dezerty": "/static/images/dezert.svg",
    "Nealkoholické nápoje": "/static/images/nealko.svg",
    "Teplé nápoje": "/static/images/teple.svg",
}


def _resolve_image_url(category: str, custom_url: str) -> str:
    cleaned = (custom_url or "").strip()
    if cleaned:
        return cleaned
    return DEFAULT_CATEGORY_IMAGES.get(category, "/static/images/hlavne.svg")


@router.get("/menu", response_class=HTMLResponse)
def menu_page(
    request: Request,
    employee: Employee = Depends(require_login),
    db: Session = Depends(get_db),
):
    """Vykreslí grafický jedálny a nápojový lístok s produktovými kartami."""
    items = (
        db.query(MenuItem)
        .order_by(MenuItem.category.asc(), MenuItem.name.asc())
        .all()
    )
    tables = db.query(DiningTable).order_by(DiningTable.table_number.asc()).all()

    return templates.TemplateResponse(
        request=request,
        name="menu.html",
        context={
            "employee": employee,
            "active_page": "menu",
            "page_title": "Jedálny lístok",
            "menu_items": items,
            "categories": VALID_CATEGORIES,
            "tables": tables,
        },
    )


@router.get("/api/menu")
def list_menu_api(
    _employee: Employee = Depends(require_api_login),
    db: Session = Depends(get_db),
):
    """Vráti zoznam všetkých položiek jedálneho lístka ako JSON."""
    items = db.query(MenuItem).order_by(MenuItem.category.asc(), MenuItem.name.asc()).all()
    return [
        {
            "id": item.id,
            "name": item.name,
            "description": item.description,
            "category": item.category,
            "price": item.price,
            "image_url": item.image_url,
            "is_available": item.is_available,
        }
        for item in items
    ]


@router.post("/api/menu", status_code=status.HTTP_201_CREATED)
def create_menu_item(
    payload: MenuItemCreate,
    _employee: Employee = Depends(require_api_login),
    db: Session = Depends(get_db),
):
    """Pridá novú položku do jedálneho lístka v SQLite."""
    item = MenuItem(
        name=payload.name,
        description=payload.description,
        category=payload.category,
        price=round(payload.price, 2),
        image_url=_resolve_image_url(payload.category, payload.image_url or ""),
        is_available=payload.is_available,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return {
        "id": item.id,
        "name": item.name,
        "message": f"Položka „{item.name}“ bola úspešne pridaná.",
    }


@router.put("/api/menu/{item_id}")
def update_menu_item(
    item_id: int,
    payload: MenuItemUpdate,
    _employee: Employee = Depends(require_api_login),
    db: Session = Depends(get_db),
):
    """Upraví existujúcu položku jedálneho lístka."""
    item = db.query(MenuItem).filter(MenuItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Položka menu nebola nájdená.")

    item.name = payload.name
    item.description = payload.description
    item.category = payload.category
    item.price = round(payload.price, 2)
    item.image_url = _resolve_image_url(payload.category, payload.image_url or "")
    item.is_available = payload.is_available

    db.commit()
    db.refresh(item)
    return {
        "id": item.id,
        "name": item.name,
        "message": f"Položka „{item.name}“ bola upravená.",
    }


@router.delete("/api/menu/{item_id}")
def delete_menu_item(
    item_id: int,
    _employee: Employee = Depends(require_api_login),
    db: Session = Depends(get_db),
):
    """Odstráni položku jedálneho lístka (historické bločky zostanú zachované)."""
    item = db.query(MenuItem).filter(MenuItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Položka menu nebola nájdená.")

    item_name = item.name
    db.delete(item)
    db.commit()
    return {"message": f"Položka „{item_name}“ bola odstránená."}