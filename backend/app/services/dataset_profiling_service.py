import re
from itertools import combinations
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
    and_,
    case
)
from sqlalchemy.orm import Session

from backend.app.database.dataset_models import Dataset, DatasetColumn


class DatasetProfileNotFoundError(Exception):
    pass


class DatasetProfileError(Exception):
    pass


def _is_identifier_column(column_name: str) -> bool:
    """
    Identify columns that represents reccord identifiers,
    rather than meaningful numerical measurements
    """

    normalized = re.sub(
        r"(?<=[a-z0-9])(?=[A-Z])",
        "_",
        column_name
    )

    tokens = re.findall(
        r"[a-zA-Z0-9]+",
        normalized.lower()
    )

    return (
        any(token in {"id", "identifier", "uuid"} for token in tokens)
        or column_name.lower().endswith("id")
    )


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

        # Potential numerical outliers 
        if column["column_type"] == "numeric":
            normalized_name = (
                name.lower()
                .replace("-", "_")
                .replace(" ", "_")
            )

            is_identifier = (
                normalized_name == "id"
                or normalized_name.endswith("_id")
                or normalized_name.endswith("_identifier")
            )

            statistics = column.get("statistics") or {}

            if not is_identifier:
                outlier_count = statistics.get("outlier_count", 0)
                outlier_percentage = statistics.get(
                    "outlier_percentage", 0
                )

                if outlier_count > 0:
                    insights.append({
                        "category": "outliers",
                        "severity": (
                            "warning" if outlier_percentage >= 5
                            else "info"
                        ),
                        "title": f"Potential outliers in {name}",
                        "description": (
                            f"{outlier_count:,} values "
                            f"({outlier_percentage:.2f}% of non-missing "
                            f"records) fall outside the 1.5 x IQR "
                            f"outlier boundaries."
                        )
                    })

        # Numerical distribution skewness 
        if column["column_type"] == "numeric":
            normalized_name = (
                name.lower()
                .replace("-", "_")
                .replace(" ", "_")
            )

            is_identifier = (
                normalized_name == "id"
                or normalized_name.endswith("_id")
                or normalized_name.endswith("_identifier")
            )

            statistics = column.get("statistics") or {}
            skewness = statistics.get("skewness")

            if not is_identifier and skewness is not None:
                absolute_skewness = abs(skewness)

                if absolute_skewness >= 1:
                    strength = "strongly"
                elif absolute_skewness >= 0.5:
                    strength = "moderately"
                else:
                    strength = "slightly"

                if absolute_skewness >= 0.5:
                    direction = (
                        "right (positive)"
                        if skewness > 0
                        else "left (negative)"
                    )

                    insights.append({
                        "category": "distribution",
                        "severity": "info",
                        "title": f"Skewed distribution in {name}",
                        "description": (
                            f"{name} is {strength} skewed to the "
                            f"{direction}. Its skewness value is "
                            f"{skewness:.4f}."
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


def _generate_quality_recommendations(
        column_profiles: list,
        overview: dict,
        data_quality: dict 
) -> list:
    """Generate actionable, rule-based data quality recommendations."""

    recommendations = []

    # Dataset-level duplicate records 
    duplicate_rows = overview["duplicate_rows"]

    if duplicate_rows > 0:
        recommendations.append({
            "category": "duplicates",
            "priority": "medium",
            "column_name": None,
            "title": "Review duplicate records",
            "description": (
                f"The dataset contains {duplicate_rows} duplicate rows."
            ),
            "suggested_action": (
                "Investigate whether these records represent genuine "
                "duplicates before removing them. Check business keys "
                "and timestapms where available."
            )
        })

    # Column-level recommendations 
    for column in column_profiles:
        name = column["column_name"]
        column_type = column["column_type"]
        missing = column["missing_count"]
        missing_percentage = column["missing_percentage"]
        distinct_count = column["distinct_count"]
        statistics = column.get("statistics") or {}

        normalized_name = (
            name.lower()
            .replace("-", "_")
            .replace(" ", "_")
        )

        is_identifier = (
            normalized_name == "id"
            or normalized_name.endswith("_id")
            or normalized_name.endswith("_identifier")
        )

        # Missing values 
        if missing > 0:
            if missing_percentage >= 50:
                recommendations.append({
                    "category": "missing_values",
                    "priority": "high",
                    "column_name": name,
                    "title": f"Assess usefulness of {name}",
                    "description": (
                        f"{missing_percentage:.1f}% of values in "
                        f"{name} are missing."
                    ),
                    "suggested_action": (
                        "Investigate why values are missing and whether "
                        "the column is important to your analysis. "
                        "Avoid automatic imputation at this level "
                        "of missingness."
                    )
                })

            elif column_type == "numeric":
                skewness = statistics.get("skewness")
                outlier_percentage = statistics.get(
                    "outlier_percentage", 0
                )

                use_median = (
                    (skewness is not None and abs(skewness) >= 0.5)
                    or outlier_percentage >= 5
                )

                method = (
                    "median imputation may be worth evaluating"
                    if use_median
                    else "mean or median imputation may be worth evaluating"
                )

                recommendations.append({
                    "category": "missing_values",
                    "priority": (
                        "medium" if missing_percentage >= 5
                        else "low"
                    ),
                    "column_name": name,
                    "title": f"Review missing values in {name}",
                    "description": (
                        f"{name} has {missing_percentage:.1f}% missing values."
                    ),
                    "suggested_action": (
                        "Investigate the missingness pattern first. "
                        f"If imputation is appropriate, {method}. "
                        "Compare the impact on your analysis."
                    )
                })

            else:
                recommendations.append({
                    "category": "missing_values",
                    "priority": (
                        "medium" if missing_percentage >=5 else "low"
                    ),
                    "column_name": name,
                    "title": f"Review missing values in {name}",
                    "description": (
                        f"{name} has {missing_percentage:.1f}% "
                        "missing values."
                    ),
                    "suggested_action": (
                        "Investigate why values are missing. Depending "
                        "on the meaning of the column, consider an "
                        "'Unknown' category or mode imputation."
                    )
                })

        # Potential numerical outliers 
        if column_type == "numeric" and not is_identifier:
            outlier_count = statistics.get("outlier_count", 0)
            outlier_percentage = statistics.get("outlier_percentage", 0)

            if outlier_count > 0 and outlier_percentage >= 5:
                recommendations.append({
                    "category": "outliers",
                    "priority": "medium",
                    "column_name": name,
                    "title": f"Investigate outliers in {name}",
                    "description": (
                        f"{outlier_count:,} values "
                        f"({outlier_percentage:.2f}%) are outside "
                        "the 1.5 x IQR boundaries."
                    ),
                    "suggested_action": (
                        "Inspect extreme values to determine whether "
                        "they are valid observations or data errors. "
                        "Consider robust statistical methods before "
                        "deciding whether to transform or remove them."
                    )
                })

            # Strongly skewed numerical distributions 
            if column_type == "numeric" and not is_identifier:
                skewness = statistics.get("skewness")

                if skewness is not None and abs(skewness) >= 1:
                    recommendations.append({
                        "category": "distribution",
                        "priority": "low",
                        "column_name": name,
                        "title": f"Consider robust analysis for {name}",
                        "description": (
                            f"{name} has a strongly skewed distribution "
                            f"skewness: {skewness:.2f}"
                        ),
                        "suggested_action": (
                            "Consider using median and interquartile range "
                            "instead of relying only on mean and standard "
                            "deviation. Evaluate transformations if they "
                            "make sense for the data."
                        )
                    })

    return recommendations



def _calculate_correlation(db, table, numeric_columns):
    """
    Calculates notable Pearson correlations between numeric column.

    Uses PostgreSQL corr() so the full dataset does not need
    to be loaded into python.
    """

    pairs = list(combinations(numeric_columns, 2))
    correlations = []

    # Process pairs in batches to avoid excessively large SQL queries 
    batch_size = 300

    for start in range(0, len(pairs), batch_size):
        batch = pairs[start:start + batch_size]

        expressions = []

        for index, (left, right) in enumerate(batch):
            left_column = table.c[left["database_column_name"]]
            right_column = table.c[right["database_column_name"]]

            expressions.extend([
                func.corr(left_column, right_column).label(
                    f"correlation_{index}"
                ),
                func.count(
                    case(
                        (
                            and_(
                                left_column.is_not(None),
                                right_column.is_not(None)
                            ),
                            1
                        )
                    )
                ).label(f"sample_size_{index}")
            ])

        result = db.execute(
            select(*expressions).select_from(table)
        ).one()

        for index, (left, right) in enumerate(batch):
            coefficient = result._mapping[f"correlation_{index}"]
            sample_size = result._mapping[f"sample_size_{index}"]

            if coefficient is None or sample_size < 30:
                continue

            coefficient = float(coefficient)

            if abs(coefficient) < 0.30:
                continue

            correlations.append({
                "column_1": left["column_name"],
                "column_2": right["column_name"],
                "correlation": round(coefficient, 4),
                "sample_size": sample_size
            })

    correlations.sort(
        key=lambda item: abs(item["correlation"]),
        reverse=True
    )

    return correlations


def _calculate_correlation_matrix(db, table, numeric_columns):
    """
    Calculates a complete Pearson correlation matrix.

    Unlike _calculate_correlation(), this includes weak
    correlations so the frontend can display a full heatmap.
    """

    column_names = [
        item["column_name"] for item in numeric_columns
    ]

    size = len(numeric_columns)

    # Initialize an empty square matrix 
    matrix = [
        [None for _ in range(size)]
        for _ in range(size)
    ]

    # A column is perfectly correlated with itself 
    for index in range(size):
        matrix[index][index] = 1.0

    pairs = list(combinations(range(size), 2))
    batch_size = 300

    for start in range(0, len(pairs), batch_size):
        batch = pairs[start:start + batch_size]
        expressions = []

        for index, (left_index, right_index) in enumerate(batch):
            left = numeric_columns[left_index]
            right = numeric_columns[right_index]

            left_column = table.c[left["database_column_name"]]
            right_column = table.c[right["database_column_name"]]

            expressions.extend([
                func.corr(left_column, right_column).label(
                    f"correlation_{index}"
                ),
                func.count(
                    case(
                        (
                            and_(
                                left_column.is_not(None),
                                right_column.is_not(None)
                            ),
                            1
                        )
                    )
                ).label(f"sample_size_{index}")
            ])

        result = db.execute(
            select(*expressions).select_from(table)
        ).one()

        for index, (left_index, right_index) in enumerate(batch):
            coefficient = result._mapping[f"correlation_{index}"]
            sample_size = result._mapping[f"sample_size_{index}"]

            if coefficient is None or sample_size < 30:
                continue

            coefficient = round(float(coefficient), 4)

            matrix[left_index][right_index] = coefficient
            matrix[right_index][left_index] = coefficient

    return {
        "columns": column_names,
        "values": matrix
    }


def _generate_correlation_insights(correlations):
    insights = []

    for item in correlations:
        coefficient = item["correlation"]
        column_1 = item["column_1"]
        column_2 = item["column_2"]
        sample_size = item["sample_size"]

        absolute_r = abs(coefficient)

        if absolute_r >= 0.70:
            strength = "very strong"
        elif absolute_r >= 0.50:
            strength = "strong"
        else:
            strength = "moderate"

        if coefficient > 0:
            direction = "positive"
            explanation = (
                f"As {column_1} increases, {column_2} "
                "tends to increase."
            )
        else:
            direction = "negative"
            explanation = (
                f"As {column_1} increases, {column_2} "
                "tends to decrease."
            )

        insights.append({
            "category": "correlation",
            "severity": "info",
            "title": (
                f"{strength.capitalize()} {direction} "
                f"relationship: {column_1} and {column_2}"
            ),
            "description": (
                f"{explanation} The Pearson correlation is "
                f"{coefficient:.3f}, basedd on {sample_size} "
                "paired observations. This indicates association, "
                "not causation."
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

    numeric_columns = []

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
                    func.stddev_pop(column).label("std"),
                    func.percentile_cont(0.5)
                    .within_group(column)
                    .label("median"),
                    func.percentile_cont(0.25)
                    .within_group(column)
                    .label("q1"),
                    func.percentile_cont(0.75)
                    .within_group(column)
                    .label("q3"),
                    func.count(column).label("non_missing_count"),
                    func.avg(func.power(column, 2)).label("second_moment"),
                    func.avg(func.power(column, 3)).label("third_moment"),
                )
                .where(column.is_not(None))
            ).one()

            # Calculate skewness using the first three raw moments 
            skewness = None

            if statistics.std is not None:
                mean = float(statistics.mean)
                std = float(statistics.std)

                if std > 0:
                    second_moment = float(statistics.second_moment)
                    third_moment = float(statistics.third_moment)

                    central_third_moment = (
                        third_moment
                        - 3 * mean * second_moment
                        + 2 * mean ** 3
                    )

                    skewness = round(
                        central_third_moment / (std ** 3),
                        4
                    )

            # Calculate IQR-based outliers 
            outlier_count = 0
            outlier_percentage = 0.0

            if statistics.q1 is not None and statistics.q3 is not None:
                q1 = float(statistics.q1)
                q3 = float(statistics.q3)

                iqr = q3 - q1

                if iqr > 0:
                    lower_bound = q1 - (1.5 * iqr)
                    upper_bound = q3 + (1.5 * iqr)

                    outlier_count = db.scalar(
                        select(func.count(column)).where(
                            (column < lower_bound) | 
                            (column > upper_bound)
                        )
                    ) or 0

                if statistics.non_missing_count > 0:
                    outlier_percentage = (
                        outlier_count / statistics.non_missing_count
                    ) * 100



            profile["statistics"] = {
                "mean": _serialize_value(statistics.mean),
                "median": _serialize_value(statistics.median),
                "min": _serialize_value(statistics.min),
                "max": _serialize_value(statistics.max),
                "standard_deviation": _serialize_value(statistics.std),
                "q1": _serialize_value(statistics.q1),
                "q3": _serialize_value(statistics.q3),
                "skewness": skewness,
                "outlier_count": outlier_count,
                "outlier_percentage": round(outlier_percentage, 2)        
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

            if distinct_count > 1 and not _is_identifier_column(
                column_metadata.column_name
            ):
                numeric_columns.append({
                    "column_name": column.name,
                    "database_column_name": database_name
                })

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

    correlations = _calculate_correlation(
        db=db,
        table=table,
        numeric_columns=numeric_columns
    )

    correlation_matrix = _calculate_correlation_matrix(
        db=db,
        table=table,
        numeric_columns=numeric_columns
    )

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

    recommendations = _generate_quality_recommendations(
        column_profiles=column_profiles,
        overview=overview,
        data_quality=data_quality
    )

    # Add correlation insights 
    insights.extend(
        _generate_correlation_insights(correlations)
    )

    return {
        "dataset_id": dataset.dataset_id,
        "filename": dataset.original_filename,
        "overview": overview,
        "data_quality": data_quality,
        "insights": insights,
        "recommendations": recommendations,
        "columns": column_profiles,
        "correlations": correlations,
        "correlation_matrix": correlation_matrix
    }