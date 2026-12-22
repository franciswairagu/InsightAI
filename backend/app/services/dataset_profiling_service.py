from decimal import Decimal
from datetime import date, datetime

from sqlalchemy import (
    MetaData,
    Table,
    select,
    func,
    Integer,
    BigInteger,
    SmallInteger,
    Float,
    Numeric,
    Date,
    DateTime,
    Boolean
)
from sqlalchemy.orm import Session

from backend.app.database.dataset_models import Dataset, DatasetColumn


class DatasetProfileNotFoundError(Exception):
    pass


class DatasetProfileError(Exception):
    pass


def _serialize_value(value):
    """Convert database values into JSON-friendly Python values"""
    if isinstance(value, Decimal):
        return float(value)

    if isinstance(value, (date, datetime)):
        return value.isoformat()

    return value


def _get_top_values(db: Session, column, limit: int = 5) -> list:
    """Return the most frequent non-null values for a column"""
    statement = (
        select(
            column.label("value"),
            func.count().label("count")
        )
        .where(column.is_not(None))
        .group_by(column)
        .order_by(func.count().desc())
        .limit(limit)
    )

    rows = db.execute(statement).all()

    return [
        {
            "value": _serialize_value(row.value),
            "count": row.count
        }
        for row in rows
    ]


def profile_dataset(db:Session, dataset_id: int) -> dict:
    # Retrieve dataset metadata 
    dataset = db.get(Dataset, dataset_id)

    if dataset is None:
        raise DatasetProfileNotFoundError(
            "This dataset is not available for profiling."
        )

    # Retieve column metadata in original order 
    statement = (
        select(DatasetColumn)
        .where(DatasetColumn.dataset_id == dataset_id)
        .order_by(DatasetColumn.ordinal_position)
    )

    dataset_columns = db.scalars(statement).all()

    if not dataset_columns:
        raise DatasetProfileError(
            "No column metadata was found for this dataset."
        )

    # Reflect the actual PostgreSQL table 
    metadata = MetaData()


    try:
        table = Table(
            dataset.table_name,
            metadata,
            schema="uploaded_data",
            autoload_with=db.get_bind()
        )

    except Exception as e:
        raise DatasetProfileError(
            "The dataset table could not be inspected."
        ) from e

    # Calculate actual row count 
    total_rows = db.scalar(
        select(func.count()).select_from(table)
    ) or 0

    # Calculate duplicate rows 
    distinct_rows = (
        select(*table.c)
        .distinct()
        .subquery()
    )

    unique_row_count = db.scalar(
        select(func.count()).select_from(distinct_rows)
    ) or 0

    duplicate_rows = max(total_rows - unique_row_count, 0)

    # Profile each column 
    column_profiles = []

    total_missing = 0

    numeric_types = (
        Integer,
        BigInteger,
        SmallInteger,
        Float,
        Numeric,
    )

    for column_metadata in dataset_columns:
        database_name = column_metadata.database_column_name

        if not database_name or database_name not in table.c:
            raise DatasetProfileError(
                f"Database column mapping is invalid for "
                f"'{column_metadata.column_name}'."
            )
        
        column = table.c[database_name]
        column_type = column.type

        missing_count = column_metadata.missing_count
        total_missing += missing_count

        missing_percentage = (
            (missing_count / total_rows) * 100
            if total_rows > 0 else 0.0
        )

        distinct_count = db.scalar(
            select(
                func.count(func.distinct(column))
            )
        ) or 0

        profile = {
            "column_name": column_metadata.column_name,
            "database_column_name": database_name,
            "data_type": str(column_type),
            "missing_count": missing_count,
            "missing_percentage": round(missing_percentage, 2),
            "distinct_count": distinct_count,
            "statistics": None,
            "top_values": []
        }

        # Boolean columns are categorical, not numeric 
        if isinstance(column_type, Boolean):
            profile["column_type"] = "categorical"
            profile["top_values"] = _get_top_values(db, column)

        elif isinstance(column_type, numeric_types):
            profile["column_type"] = "numeric"

            statistics = db.execute(
                select(
                    func.avg(column).label("mean"),
                    func.min(column).label("min"),
                    func.max(column).label("max"),
                    func.percentile_cont(0.5)
                    .within_group(column)
                    .label("median")
                )
            ).one()

            profile["statistics"] = {
                "mean": _serialize_value(statistics.mean),
                "median": _serialize_value(statistics.median),
                "min": _serialize_value(statistics.min),
                "max": _serialize_value(statistics.max),
            }

            # Low-cardinality numeric columns can also be categorical 
            if distinct_count <= 10:
                profile["top_values"] = _get_top_values(db, column)

        elif isinstance(column_type, (Date, DateTime)):
            profile["column_type"] = "date"

            date_statistics = db.execute(
                select(
                    func.min(column).label("min_date"),
                    func.max(column).label("max_date")              
                )
            ).one()

            profile["statistics"] = {
                "min_date": _serialize_value(date_statistics.min_date),
                "max_date": _serialize_value(date_statistics.max_date)
            }

        else:
            profile["column_type"] = "categorical"
            profile["top_values"] = _get_top_values(db, column)


        column_profiles.append(profile)

    # Calculate overall data quality 
    total_cells = total_rows * len(dataset_columns)

    completeness = (
        ((total_cells - total_missing) / total_cells) * 100
        if total_cells > 0 else 100.0
    )

    return {
        "dataset_id": dataset.dataset_id,
        "filename": dataset.original_filename,
        "overview": {
            "row_count": total_rows,
            "column_count": len(dataset_columns),
            "duplicate_rows": duplicate_rows
        },
        "data_quality": {
            "missing_values": total_missing,
            "completeness_percentage": round(completeness, 2)
        },
        "columns": column_profiles
    }