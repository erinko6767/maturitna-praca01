"""
REŠTAURÁCIA U ERIKA – Validačné schémy vstupných údajov (schemas.py)
Používa Pydantic v2 na prísnu kontrolu dát prichádzajúcich z formulárov a API.
"""

from typing import List, Optional
from pydantic import BaseModel, Field, field_validator

VALID_CATEGORIES = [
    "Polievky",
    "Hlavné jedlá",
    "Pizza",
    "Dezerty",
    "Nealkoholické nápoje",
    "Teplé nápoje",
]


class MenuItemCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=140)
    description: str = Field(default="", max_length=500)
    category: str = Field(..., min_length=2, max_length=60)
    price: float = Field(..., gt=0, le=9999)
    image_url: Optional[str] = Field(default="")
    is_available: bool = True

    @field_validator("name", "description", "category")
    @classmethod
    def strip_text(cls, value: str) -> str:
        return value.strip()


class MenuItemUpdate(BaseModel):
    name: str = Field(..., min_length=2, max_length=140)
    description: str = Field(default="", max_length=500)
    category: str = Field(..., min_length=2, max_length=60)
    price: float = Field(..., gt=0, le=9999)
    image_url: Optional[str] = Field(default="")
    is_available: bool = True

    @field_validator("name", "description", "category")
    @classmethod
    def strip_text(cls, value: str) -> str:
        return value.strip()


class OrderItemIn(BaseModel):
    menu_item_id: int = Field(..., gt=0)
    quantity: int = Field(..., ge=1, le=99)


class OrderSaveRequest(BaseModel):
    table_id: int = Field(..., gt=0)
    note: Optional[str] = Field(default="", max_length=300)
    items: List[OrderItemIn] = Field(..., min_length=1)


class OrderPayRequest(BaseModel):
    payment_method: str = Field(default="Hotovosť", min_length=2, max_length=40)


class TableStatusUpdate(BaseModel):
    status: str = Field(..., pattern="^(volny|obsadeny|caka_na_platbu)$")


class EmployeeCreate(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    username: str = Field(..., min_length=3, max_length=60)
    password: str = Field(..., min_length=4, max_length=100)
    role: str = Field(..., pattern="^(admin|casnik)$")

    @field_validator("full_name", "username")
    @classmethod
    def clean_fields(cls, value: str) -> str:
        return value.strip()


class EmployeeUpdate(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    username: str = Field(..., min_length=3, max_length=60)
    password: Optional[str] = Field(default=None, max_length=100)
    role: str = Field(..., pattern="^(admin|casnik)$")

    @field_validator("full_name", "username")
    @classmethod
    def clean_fields(cls, value: str) -> str:
        return value.strip()