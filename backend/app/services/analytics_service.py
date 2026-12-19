from datetime import date, datetime
from decimal import Decimal

def is_numeric(value):
    return isinstance(value, (int, float, Decimal)) and not isinstance(value, bool)


def is_date(value):
    return isinstance(value, (date, datetime))


def analyze_results(results: dict) -> dict:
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

    for column in columns:
        values = [
            row[column]
            for row in rows
            if row[column] is not None 
        ]

        if not values:
            continue

        if all(is_numeric(value) for value in values):
            numeric_columns.append(column)

        elif all(is_date(value) for value in values):
            date_columns.append(column)

        else:
            categorical_columns.append(column)

    # Time-series visualization take priority 
    if date_columns and numeric_columns:
        return {
            "chart_type": "line",
            "x_column": date_columns[0],
            "y_column": numeric_columns[0],
            "reason": "A date column and numerical metric were found"
        }

    # Category versus numerical metric
    if categorical_columns and numeric_columns:
        category = categorical_columns[0]
        metric = numeric_columns[0]

        if len(rows) <= 5:
            return {
                "chart_type": "pie",
                "x_column": category,
                "y_column": metric,
                "reason": "A small number of categories and a numerical metric were found"
            }

        return {
            "chart_type": "bar",
            "x_column": category,
            "y_column": metric,
            "reason": "A categorical column and numerical metric were found"
        }

    return {
        "chart_type": None,
        "x_column": None,
        "y_column": None,
        "reason": "No suitable combination of columns was found"
    }