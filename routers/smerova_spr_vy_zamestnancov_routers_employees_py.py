"""
REŠTAURÁCIA U ERIKA – Správa zamestnancov (routers/employees.py)
Umožňuje zobrazovať, pridávať, upravovať a odstraňovať účty zamestnancov
s bezpečným hashovaním hesiel.
"""

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from auth import hash_password, require_admin_api, require_login
from database import BASE_DIR, get_db
from models import Employee, Order
from schemas import EmployeeCreate, EmployeeUpdate

router = APIRouter(tags=["Zamestnanci"])
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


@router.get("/zamestnanci", response_class=HTMLResponse)
def employees_page(
    request: Request,
    employee: Employee = Depends(require_login),
    db: Session = Depends(get_db),
):
    """Zobrazí stránku správy zamestnancov."""
    employees = db.query(Employee).order_by(Employee.id.asc()).all()
    return templates.TemplateResponse(
        request=request,
        name="zamestnanci.html",
        context={
            "employee": employee,
            "active_page": "zamestnanci",
            "page_title": "Zamestnanci",
            "employees": employees,
        },
    )


@router.post("/api/zamestnanci", status_code=status.HTTP_201_CREATED)
def create_employee(
    payload: EmployeeCreate,
    _admin: Employee = Depends(require_admin_api),
    db: Session = Depends(get_db),
):
    """Vytvorí nového zamestnanca s bezpečne zahashovaným heslom."""
    existing = db.query(Employee).filter(Employee.username == payload.username).first()
    if existing:
        raise HTTPException(
            status_code=400,
            detail=f"Používateľské meno „{payload.username}“ už existuje.",
        )

    new_emp = Employee(
        full_name=payload.full_name,
        username=payload.username,
        password_hash=hash_password(payload.password),
        role=payload.role,
        is_active=True,
    )
    db.add(new_emp)
    db.commit()
    db.refresh(new_emp)
    return {
        "id": new_emp.id,
        "message": f"Zamestnanec {new_emp.full_name} bol úspešne pridaný.",
    }


@router.put("/api/zamestnanci/{emp_id}")
def update_employee(
    emp_id: int,
    payload: EmployeeUpdate,
    admin: Employee = Depends(require_admin_api),
    db: Session = Depends(get_db),
):
    """Upraví údaje zamestnanca a voliteľne nastaví nové zahashované heslo."""
    emp = db.query(Employee).filter(Employee.id == emp_id).first()
    if not emp:
        raise HTTPException(status_code=404, detail="Zamestnanec nebol nájdený.")

    duplicate = (
        db.query(Employee)
        .filter(Employee.username == payload.username, Employee.id != emp_id)
        .first()
    )
    if duplicate:
        raise HTTPException(
            status_code=400,
            detail=f"Používateľské meno „{payload.username}“ už používa iný zamestnanec.",
        )

    if emp.id == admin.id and payload.role != "admin":
        raise HTTPException(
            status_code=400,
            detail="Nemôžete sami sebe odobrať rolu administrátora.",
        )

    emp.full_name = payload.full_name
    emp.username = payload.username
    emp.role = payload.role
    if payload.password and payload.password.strip():
        if len(payload.password.strip()) < 4:
            raise HTTPException(
                status_code=400,
                detail="Nové heslo musí mať aspoň 4 znaky.",
            )
        emp.password_hash = hash_password(payload.password.strip())

    db.commit()
    return {"message": f"Údaje zamestnanca {emp.full_name} boli aktualizované."}


@router.delete("/api/zamestnanci/{emp_id}")
def delete_employee(
    emp_id: int,
    admin: Employee = Depends(require_admin_api),
    db: Session = Depends(get_db),
):
    """Odstráni zamestnanca, ak nie je aktuálne prihlásený a nemá historické objednávky."""
    emp = db.query(Employee).filter(Employee.id == emp_id).first()
    if not emp:
        raise HTTPException(status_code=404, detail="Zamestnanec nebol nájdený.")
    if emp.id == admin.id:
        raise HTTPException(
            status_code=400,
            detail="Nemôžete odstrániť svoj vlastný prihlásený účet.",
        )

    has_orders = db.query(Order).filter(Order.employee_id == emp.id).first()
    if has_orders:
        raise HTTPException(
            status_code=400,
            detail="Zamestnanca nemožno odstrániť, pretože má v databáze priradené objednávky.",
        )

    emp_name = emp.full_name
    db.delete(emp)
    db.commit()
    return {"message": f"Zamestnanec {emp_name} bol odstránený."}