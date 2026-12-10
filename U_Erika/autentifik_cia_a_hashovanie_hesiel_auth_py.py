"""
REŠTAURÁCIA U ERIKA – Bezpečnosť, hashovanie hesiel a relácie (auth.py)
Používa PBKDF2-HMAC-SHA256 (260 000 iterácií + náhodná soľ) zo štandardnej
knižnice Pythonu a kryptograficky podpísané HttpOnly cookies (HMAC-SHA256).
"""

import base64
import hashlib
import hmac
import json
import os
import secrets
import time
from typing import Optional

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from database import get_db
from models import Employee

# Tajný podpisový kľúč relácie (pre lokálnu prevádzku sa udržiava deterministicky alebo cez ENV)
SECRET_KEY: str = os.environ.get(
    "U_ERIKA_SECRET_KEY",
    "u-erika-restauracia-tajny-podpisovy-kluc-2026-sk",
)
SESSION_COOKIE_NAME: str = "u_erika_session"
SESSION_MAX_AGE_SECONDS: int = 60 * 60 * 12  # 12 hodín
PBKDF2_ITERATIONS: int = 260_000


class AuthRedirectException(Exception):
    """Výnimka na presmerovanie neprihláseného používateľa na /login."""


def hash_password(plain_password: str) -> str:
    """Vytvorí bezpečný hash hesla vo formáte pbkdf2_sha256$iteracie$sol$hash."""
    salt = secrets.token_hex(16)
    derived = hashlib.pbkdf2_hmac(
        "sha256",
        plain_password.encode("utf-8"),
        salt.encode("utf-8"),
        PBKDF2_ITERATIONS,
    )
    digest = derived.hex()
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt}${digest}"


def verify_password(plain_password: str, stored_hash: str) -> bool:
    """Overí heslo konštantným porovnaním (ochrana pred timing útokmi)."""
    try:
        algorithm, iter_str, salt, expected_digest = stored_hash.split("$")
        if algorithm != "pbkdf2_sha256":
            return False
        derived = hashlib.pbkdf2_hmac(
            "sha256",
            plain_password.encode("utf-8"),
            salt.encode("utf-8"),
            int(iter_str),
        )
        return hmac.compare_digest(derived.hex(), expected_digest)
    except (ValueError, TypeError):
        return False


def create_session_token(employee_id: int) -> str:
    """Vytvorí podpísaný token relácie pre HttpOnly cookie."""
    payload = {
        "uid": employee_id,
        "exp": int(time.time()) + SESSION_MAX_AGE_SECONDS,
    }
    raw_payload = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    encoded_payload = base64.urlsafe_b64encode(raw_payload).decode("ascii")
    signature = hmac.new(
        SECRET_KEY.encode("utf-8"),
        encoded_payload.encode("ascii"),
        hashlib.sha256,
    ).hexdigest()
    return f"{encoded_payload}.{signature}"


def verify_session_token(token: str) -> Optional[int]:
    """Overí podpis aj platnosť tokenu a vráti ID zamestnanca alebo None."""
    try:
        encoded_payload, provided_sig = token.split(".", 1)
        expected_sig = hmac.new(
            SECRET_KEY.encode("utf-8"),
            encoded_payload.encode("ascii"),
            hashlib.sha256,
        ).hexdigest()
        if not hmac.compare_digest(provided_sig, expected_sig):
            return None

        padded = encoded_payload + "=" * (-len(encoded_payload) % 4)
        payload = json.loads(base64.urlsafe_b64decode(padded).decode("utf-8"))
        if int(payload.get("exp", 0)) < int(time.time()):
            return None
        return int(payload["uid"])
    except (ValueError, KeyError, json.JSONDecodeError):
        return None


def get_current_employee(
    request: Request,
    db: Session = Depends(get_db),
) -> Optional[Employee]:
    """Načíta aktuálne prihláseného zamestnanca z cookie, alebo vráti None."""
    token = request.cookies.get(SESSION_COOKIE_NAME)
    if not token:
        return None
    employee_id = verify_session_token(token)
    if not employee_id:
        return None
    return (
        db.query(Employee)
        .filter(Employee.id == employee_id, Employee.is_active.is_(True))
        .first()
    )


def require_login(
    employee: Optional[Employee] = Depends(get_current_employee),
) -> Employee:
    """Vyžaduje prihlásenie pre HTML stránky – neprihláseného presmeruje na /login."""
    if not employee:
        raise AuthRedirectException()
    return employee


def require_api_login(
    employee: Optional[Employee] = Depends(get_current_employee),
) -> Employee:
    """Vyžaduje prihlásenie pre JSON API endpointy – vráti HTTP 401."""
    if not employee:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Pre vykonanie tejto akcie musíte byť prihlásený.",
        )
    return employee


def require_admin_api(
    employee: Employee = Depends(require_api_login),
) -> Employee:
    """Vyžaduje rolu administrátora pre správu citlivých údajov."""
    if employee.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Túto operáciu môže vykonať iba administrátor.",
        )
    return employee