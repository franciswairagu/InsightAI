from datetime import datetime

from sqlalchemy import (
    DateTime,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.app.database.base import Base

class User(Base):
    __tablename__ = "users"

    __table_args__ =  (
        UniqueConstraint("google_sub", name="uq_users_google_sub"),
    )

    user_id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )

    google_sub: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    email: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        index=True
    )

    full_name: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True
    )

    profile_picture: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    role: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="user",
        server_default="user",
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

    datasets: Mapped[list["Dataset"]] = relationship(
        back_populates="user"
    )