from __future__ import annotations

from datetime import date, datetime 
from decimal import Decimal

from sqlalchemy import (
    Date, DateTime, ForeignKey,
    Integer, Numeric, String, func
)

from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.app.database.base import Base


class Customer(Base):
    __tablename__ = "customers"

    customer_id: Mapped[int] = mapped_column(
        Integer, primary_key=True
    )
    name: Mapped[str] = mapped_column(
        String(100), nullable=False
    )
    email: Mapped[str] = mapped_column(
        String(150), nullable=False
    )
    location: Mapped[str] = mapped_column(
        String(100), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now()
    )
    orders: Mapped[list[Order]] = relationship(
        back_populates="customer"
    )


class Product(Base):
    __tablename__ = "products"

    product_id: Mapped[int] = mapped_column(
        Integer, primary_key=True
    )
    product_name: Mapped[str] = mapped_column(
        String(150), nullable=True
    )
    category: Mapped[str] = mapped_column(
        String(100), nullable=True
    )
    unit_price: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False
    )
    order_items: Mapped[list[OrderItem]] = relationship(
        back_populates="product"
    )


class Order(Base):
    __tablename__ = "orders"

    order_id: Mapped[int] = mapped_column(
        Integer, primary_key=True
    )
    customer_id: Mapped[int] = mapped_column(
        ForeignKey("customers.customer_id"),
        nullable=False
    )
    order_date: Mapped[date] = mapped_column(
        Date, nullable=False
    )
    customer: Mapped[Customer] = relationship(
        back_populates="orders"
    )
    items: Mapped[list[OrderItem]] = relationship(
        back_populates="order"
    )


class OrderItem(Base):
    __tablename__ = "order_items"

    item_id: Mapped[int] = mapped_column(
        Integer, primary_key=True
    )
    order_id: Mapped[int] = mapped_column(
        ForeignKey("orders.order_id"),
        nullable=False
    )
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.product_id"),
        nullable=False
    )
    quantity: Mapped[int] = mapped_column(
        Integer, nullable=False
    )
    unit_price: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False
    )
    order: Mapped[Order] = relationship(
        back_populates="items"
    )
    product: Mapped[Product] = relationship()