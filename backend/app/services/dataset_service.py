from io import BytesIO
from uuid import uuid4
from sqlalchemy.orm import Session
from backend.app.database.dataset_models import (
    Dataset,
    DatasetColumn
)

import pandas as pd


class CSVValidationError(Exception):
    pass


def inspect_csv(file_content: bytes) -> dict:
    try:
        df = pd.read_csv(BytesIO(file_content))

    except pd.errors.EmptyDataError:
        raise CSVValidationError(
            "The CSV file is empty"
        )

    except pd.errors.ParserError:
        raise CSVValidationError(
            "The CSV file has an invalid structure"
        )

    except UnicodeDecodeError:
        raise CSVValidationError(
            "The CSV file must use a supported text encooding"
        )

    if df.empty:
        raise CSVValidationError(
            "The CSV file contains no data rows."
        )

    if len(df.columns) == 0:
        raise CSVValidationError(
            "The CSV file has no columns."
        )

    report = {
        "total_rows": int(df.shape[0]),
        "total_columns": int(df.shape[1]),
        "column_names": df.columns.tolist(),
        "column_types": {
            column: str(dtype)
            for column, dtype in df.dtypes.items()
        },
        "missing_values": {
            column: int(count)
            for column, count in df.isnull().sum().items()
        },
        "duplicated_rows": int(df.duplicated().sum())
    }

    return report

def register_dataset(
        db: Session,
        filename: str,
        report: dict,
) -> Dataset:

    dataset = Dataset(
        original_filename=filename,
        table_name=f"pending_{uuid4().hex}",
        row_count=report["total_rows"],
        column_count=report["total_columns"],
        status="inspected"
    )

    try:
        db.add(dataset)

        for position, column_name in enumerate(
            report["column_names"], start=1
        ):
            column = DatasetColumn(
                column_name=column_name,
                inferred_type=report["column_types"][column_name],
                ordinal_position=position,
                missing_count=report["missing_values"][column_name]
            )

            dataset.columns.append(column)

        db.flush()

        dataset.table_name = f"dataset_{dataset.dataset_id:06d}"

        db.commit()
        db.refresh(dataset)

    except Exception:
        db.rollback()
        raise

    return dataset
