from datetime import datetime

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Integer,
    String,
    func
)

from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.database.base import Base

class Dataset(Base):
    __tablename__ = "datasets"

    dataset_id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True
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

