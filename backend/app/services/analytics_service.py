
from datetime import date, datetime
from decimal import Decimal


def is_numeric(value):
    return isinstance(value, (int, float, Decimal)) and not isinstance(value, bool)


def is_date(value):
    return isinstance(value, (date, datetime))


def analyze_results(results: dict, question: str = "") -> dict:
    columns = results["columns"]
    rows = results["rows"]

    if not rows or len(columns) < 2:
        return {
            "chart_type": None,
            "x_column": None,
            "y_column": None,
            "reason": "Not enough data for a meaningful chart"
        }

    numeric_columns = []
    date_columns = []
    categorical_columns = []

    # Determine whether the question explicitly requests a pie chart.
    question_lower = question.lower()

    pie_keywords = [
        "proportion",
        "percentage",
        "percent",
        "share",
        "distribution",
        "composition",
        "breakdown"
    ]

    wants_pie = any(
        keyword in question_lower
        for keyword in pie_keywords
    )

    # Classify result columns.
    for column in columns:
        values = [
            row[column]
            for row in rows
            if row[column] is not None
        ]

        if not values:
            continue

        if all(is_date(value) for value in values):
            date_columns.append(column)

        elif all(is_numeric(value) for value in values):
            numeric_columns.append(column)

        else:
            categorical_columns.append(column)

    # 1. Prioritize date-based visualizations.
    if date_columns and numeric_columns:
        return {
            "chart_type": "line",
            "x_column": date_columns[0],
            "y_column": numeric_columns[0],
            "reason": "A date column and numerical metric were found"
        }

    # 2. Identify numerical metrics using column names.
    metric_keywords = [
        "count", "total", "sum", "average", "avg",
        "mean", "amount", "revenue", "sales",
        "price", "fare", "quantity", "rate",
        "frequency", "passengers", "records"
    ]

    metric_column = None

    for column in numeric_columns:
        if any(keyword in column.lower() for keyword in metric_keywords):
            metric_column = column
            break

    if metric_column is None and numeric_columns:
        metric_column = numeric_columns[-1]

    # 3. Categorical versus numerical metric.
    if categorical_columns and metric_column:
        category = categorical_columns[0]

        unique_categories = len({
            str(row[category])
            for row in rows
            if row[category] is not None
        })

        chart_type = (
            "pie"
            if wants_pie and unique_categories <= 5
            else "bar"
        )

        return {
            "chart_type": chart_type,
            "x_column": category,
            "y_column": metric_column,
            "reason": (
                "The question asks for a proportional distribution"
                if chart_type == "pie"
                else "A categorical comparison is best represented by a bar chart"
            )
        }

    # 4. Handle numerical categories such as Pclass and Survived.
    if len(numeric_columns) >= 2:
        category_candidates = []

        for column in numeric_columns:
            unique_values = {
                str(row[column])
                for row in rows
                if row[column] is not None
            }

            if len(unique_values) <= 10:
                category_candidates.append(column)

        if category_candidates:
            category = category_candidates[0]

            remaining_metrics = [
                column
                for column in numeric_columns
                if column != category
            ]

            if remaining_metrics:
                metric = (
                    metric_column
                    if metric_column in remaining_metrics
                    else remaining_metrics[0]
                )

                unique_categories = len({
                    str(row[category])
                    for row in rows
                    if row[category] is not None
                })

                chart_type = (
                    "pie"
                    if wants_pie and unique_categories <= 5
                    else "bar"
                )

                return {
                    "chart_type": chart_type,
                    "x_column": category,
                    "y_column": metric,
                    "reason": (
                        "The question asks for a proportional distribution"
                        if chart_type == "pie"
                        else "A numerical category is compared against a numerical metric"
                    )
                }

    return {
        "chart_type": None,
        "x_column": None,
        "y_column": None,
        "reason": "No suitable combination of columns was found"
    }