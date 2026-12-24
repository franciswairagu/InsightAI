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
    Boolean,
    case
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


def _get_top_values(db: Session, column, limit: int = 10) -> list:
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


def _get_numeric_histogram(
        db: Session,
        column,
        min_value,
        max_value,
        bins: int = 10
) -> list:
    """
    Calculate equal-width numeric histogram bins in PostgreSQL
    """
    if min_value == max_value:
        count = db.scalar(
            select(func.count(column))
            .where(column.is_not(None))
        ) or 0

        return [{
            "bin_start": _serialize_value(min_value),
            "bin_end": _serialize_value(max_value),
            "count": count 
        }]

    # PosstgreSQL width_bucket asssigns the maximum value to bin bins + 1
    # Explicitly place it in the final bin instead 
    bucket = case(
        (column == max_value, bins),
        else_=func.width_bucket(
            column,
            min_value,
            max_value,
            bins 
        )
    )

    statement = (
        select(
            bucket.label("bucket"),
            func.count(column).label("count")
        )
        .where(column.is_not(None))
        .group_by(bucket)
        .order_by(bucket)
    )

    rows = db.execute(statement).all()

    counts = {
        int(row.bucket): row.count
        for row in rows 
    }

    min_number = float(min_value)
    max_number = float(max_value)
    bin_width = (max_number - min_number) / bins

    histogram = []

    for index in range(1, bins + 1):
        bin_start = min_number + (index - 1) * bin_width
        bin_end = (
            max_number
            if index == bins
            else min_number + index * bin_width
        )

        histogram.append(
            {
                "bin_start": round(bin_start, 4),
                "bin_end": round(bin_end, 4),
                "count": counts.get(index, 0)
            }
        )

    return histogram


def _generate_profile_insights(
        column_profiles: list,
        overview: dict,
        data_quality: dict
) -> list:
    """Generate factual, rule-based insights from profiling results"""

    insights = []

    # Overall data quality 
    completeness = data_quality["completeness_percentage"]

    if completeness < 100:
        insights.append({
            "category": "data_quality",
            "severity": "warning" if completeness < 90 else "info",
            "title": "missing data detected",
            "description": (
                f"The dataset is {completeness:.1f}% complete, "
                f"with {data_quality['missing_values']:,} missing values."
            )
        })

    if overview["duplicate_rows"] > 0:
        insights.append(
            {
                "category": "data_quality",
                "severity": "warning",
                "title": "Duplicate records detected",
                "description": (
                    f"{overview['duplicate_rows']:,} duplicate rows "
                    "were found in the dataset."
                )
            }
        )

    # Column-level insights 
    for column in column_profiles:
        name = column["column_name"]
        missing = column["missing_count"]
        missing_percentage = column["missing_percentage"]

        if missing > 0:
            insights.append({
                "category": "missing_values",
                "severity": "warning" if missing_percentage >= 5 else "info",
                "title": f"Missing values in {name}",
                "description": (
                    f"{name} contains {missing:,} missing values "
                    f"({missing_percentage:.1f}% of its records.)"
                )
            })

        # Dominant category detection 
        if (
            column["column_type"] in {"categorical", "numeric"}
            and 1 < column["distinct_count"] <= 10
            and column["top_values"]
        ):
            top_value = column["top_values"][0]

            non_missing = overview["row_count"] - missing

            if non_missing > 0:
                percentage = (
                    top_value["count"] / non_missing
                ) * 100

                if percentage >= 50:
                    insights.append({
                        "category": "distribution",
                        "severity": "info",
                        "title": f"Dominant value in {name}",
                        "description": (
                            f"'{top_value['value']}' is the most frequent "
                            f"value in {name}, representing "
                            f"{percentage:.1f}% of non-missing records."
                        )
                    })

        # Concentrated numerical distribution 
        
        # 4. Concentrated continuous numerical distributions
        if (
            column["column_type"] == "numeric"
            and column["distinct_count"] > 10
        ):
            normalized_name = name.lower().replace("-", "_").replace(" ", "_")

            is_identifier = (
                normalized_name == "id"
                or normalized_name.endswith("_id")
                or normalized_name.endswith("_identifier")
            )

            if not is_identifier:
                histogram = column.get("histogram", [])

                if histogram:
                    total = sum(item["count"] for item in histogram)

                    if total > 0:
                        largest_bin = max(
                            histogram,
                            key=lambda item: item["count"]
                        )

                        percentage = (
                            largest_bin["count"] / total
                        ) * 100

                        if percentage >= 60:
                            insights.append({
                                "category": "distribution",
                                "severity": "info",
                                "title": f"Concentrated distribution in {name}",
                                "description": (
                                    f"{percentage:.1f}% of non-missing "
                                    f"{name} values fall between "
                                    f"{largest_bin['bin_start']} and "
                                    f"{largest_bin['bin_end']}."
                                )
                            })


    return insights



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
            "top_values": [],
            "histogram": []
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

            profile["histogram"] = _get_numeric_histogram(
                db=db,
                column=column,
                min_value=statistics.min,
                max_value=statistics.max,
                bins=10
            )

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

    overview = {
        "row_count": total_rows,
        "column_count": len(dataset_columns),
        "duplicate_rows": duplicate_rows
    }

    data_quality = {
        "missing_values": total_missing,
        "completeness_percentage": round(completeness, 2)
    }

    insights = _generate_profile_insights(
        column_profiles=column_profiles,
        overview=overview,
        data_quality=data_quality
    )

    return {
        "dataset_id": dataset.dataset_id,
        "filename": dataset.original_filename,
        "overview": overview,
        "data_quality": data_quality,
        "insights": insights,
        "columns": column_profiles
    }