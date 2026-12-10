"""
REŠTAURÁCIA U ERIKA – Relačný databázový model (models.py)
Definuje 5 prepojených tabuliek v SQLite databáze restaurant.db:
    1. employees   – zamestnanci a prihlasovacie údaje
    2. tables      – reštauračné stoly a ich stav
    3. menu_items  – jedálny a nápojový lístok
    4. orders      – objednávky prepojené so stolmi a zamestnancami
    5. order_items – položky objednávok s historickou cenou v čase objednania
"""

from datetime import datetime
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from database import Base


class Employee(Base):
    """Tabuľka zamestnancov (Administrátor / Čašník)."""
    __tablename__ = "employees"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(120), nullable=False)
    username = Column(String(60), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(30), nullable=False, default="casnik")  # admin | casnik
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, nullable=False, default=datetime.now)

    orders = relationship("Order", back_populates="employee")


class DiningTable(Base):
    """Tabuľka reštauračných stolov."""
    __tablename__ = "tables"

    id = Column(Integer, primary_key=True, index=True)
    table_number = Column(Integer, unique=True, index=True, nullable=False)
    name = Column(String(60), nullable=False)
    capacity = Column(Integer, nullable=False, default=4)
    zone = Column(String(60), nullable=False, default="Hlavná sála")
    # Stavy: volny | obsadeny | caka_na_platbu
    status = Column(String(30), nullable=False, default="volny")

    orders = relationship("Order", back_populates="table")


class MenuItem(Base):
    """Tabuľka jedál a nápojov v jedálnom lístku."""
    __tablename__ = "menu_items"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(140), nullable=False, index=True)
    description = Column(Text, nullable=False, default="")
    category = Column(String(60), nullable=False, index=True)
    price = Column(Float, nullable=False)
    image_url = Column(String(255), nullable=False, default="/static/images/hlavne.svg")
    is_available = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, nullable=False, default=datetime.now)

    order_items = relationship("OrderItem", back_populates="menu_item")


class Order(Base):
    """Tabuľka objednávok prepojená so stolom a zamestnancom."""
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    order_number = Column(String(32), unique=True, index=True, nullable=False)
    table_id = Column(Integer, ForeignKey("tables.id", ondelete="RESTRICT"), nullable=False)
    employee_id = Column(Integer, ForeignKey("employees.id", ondelete="RESTRICT"), nullable=False)
    # Stavy: otvorena | caka_na_platbu | zaplatena | zrusena
    status = Column(String(30), nullable=False, default="otvorena", index=True)
    payment_method = Column(String(40), nullable=True)  # Hotovosť | Platobná karta
    total_amount = Column(Float, nullable=False, default=0.0)
    note = Column(Text, nullable=True, default="")
    created_at = Column(DateTime, nullable=False, default=datetime.now, index=True)
    paid_at = Column(DateTime, nullable=True)

    table = relationship("DiningTable", back_populates="orders")
    employee = relationship("Employee", back_populates="orders")
    items = relationship(
        "OrderItem",
        back_populates="order",
        cascade="all, delete-orphan",
    )


class OrderItem(Base):
    """
    Položka objednávky.
    Ukladá aj názov (item_name) a jednotkovú cenu (unit_price) v čase objednania,
    aby historické bločky zostali nemenné aj po prípadnej úprave cien v menu.
    """
    __tablename__ = "order_items"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id", ondelete="CASCADE"), nullable=False)
    menu_item_id = Column(Integer, ForeignKey("menu_items.id", ondelete="SET NULL"), nullable=True)
    item_name = Column(String(140), nullable=False)
    unit_price = Column(Float, nullable=False)
    quantity = Column(Integer, nullable=False, default=1)
    subtotal = Column(Float, nullable=False, default=0.0)

    order = relationship("Order", back_populates="items")
    menu_item = relationship("MenuItem", back_populates="order_items")