from sqlalchemy import inspect, select
from sqlalchemy.orm import Session

from backend.app.database.dataset_models import (
    Dataset,
    DatasetColumn
)


class DatasetNotFoundError(Exception):
    pass


class DatasetSchemaError(Exception):
    pass


def get_dataset_schema(
        db: Session,
        dataset_id: int
) -> dict:

    # Retrieve dataset metadata 
    dataset = db.get(Dataset, dataset_id)

    if dataset is None:
        raise DatasetNotFoundError(
            f"Dataset {dataset_id} was not found."
        )

    if dataset.status != "stored":
        raise DatasetSchemaError(
            "This dataset is not available for querying."
        )

    # Retrieve column metadata in original order 
    query = (
        select(DatasetColumn)
        .where(DatasetColumn.dataset_id == dataset_id)
        .order_by(DatasetColumn.ordinal_position)
    )

    dataset_columns = db.scalars(query).all()

    if not dataset_columns:
        raise DatasetSchemaError(
            "No column metadata was found for this dataset."
        )

    # Inspect the actual PostgreSQL table 
    inspector = inspect(db.get_bind())

    actual_columns = inspector.get_columns(
        dataset.table_name,
        schema="uploaded_data"
    )

    actual_column_map = {
        column["name"]: column 
        for column in actual_columns
    }

    # Build the schema description 
    schema_columns = []

    for column in dataset_columns:
        database_name = column.database_column_name

        if not database_name:
            raise DatasetSchemaError(
                "Column mappings are missing. "
                "Please re-upload this dataset."
            )

        actual_column = actual_column_map.get(database_name)

        if actual_column is None:
            raise DatasetSchemaError(
                f"Database column '{database_name}' "
                "could not be found."
            )

        schema_columns.append({
            "original_name": column.column_name,
            "database_name": database_name,
            "data_type": str(actual_column["type"]),
            "nullable": actual_column["nullable"],
            "ordinal_position": column.ordinal_position,
        })

    return {
        "dataset_id": dataset.dataset_id,
        "filename": dataset.original_filename,
        "table_name": dataset.table_name,
        "schema": "uploaded_data",
        "columns": schema_columns
    }