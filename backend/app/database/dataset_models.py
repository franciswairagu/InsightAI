from datetime import datetime

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Integer,
    String,
    func,
    Boolean
)

from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.app.database.base import Base
from backend.app.database.user_models import User

class Dataset(Base):
    __tablename__ = "datasets"

    dataset_id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True
    )

    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.user_id", ondelete="RESTRICT"),
        nullable=True,
        index=True
    )

    original_filename: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    table_name: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        nullable=False
    )

    row_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    column_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(30),
        default="uploaded",
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),
        nullable=False
    )

    columns: Mapped[list["DatasetColumn"]] = relationship(
        back_populates="dataset",
        cascade="all, delete-orphan"
    )

    user: Mapped["User | None"] = relationship(
        back_populates="datasets"
    )


class DatasetColumn(Base):
    __tablename__ = "dataset_columns"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True
    )

    dataset_id: Mapped[int] = mapped_column(
        ForeignKey("datasets.dataset_id"),
        nullable=False
    )

    column_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    database_column_name: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True
    )

    inferred_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

    ordinal_position: Mapped[str] = mapped_column(
        Integer,
        nullable=False
    )

    missing_count: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False
    )

    dataset: Mapped["Dataset"] = relationship(
        back_populates="columns"
    )