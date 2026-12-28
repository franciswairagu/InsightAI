import re
import time
import zipfile
import pandas as pd
from io import BytesIO
from uuid import uuid4
from sqlalchemy.orm import Session
from backend.app.database.dataset_models import (
    Dataset,
    DatasetColumn
)
from sqlalchemy import (
    String, Integer, Boolean,
    Numeric, Date, DateTime, delete,
    Float, MetaData, Table, Column, Text
)
from sqlalchemy import inspect as sqlalchemy_inspect
from backend.app.database.connection import engine
from backend.app.database.query_models import QueryHistory
from decimal import Decimal
import logging

logger = logging.getLogger(__name__)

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
            for column, dtype in df.dtype.items()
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
        database_columns: list[str],
        user_id: int,
) -> Dataset:

    dataset = Dataset(
        original_filename=filename,
        table_name=f"pending_{uuid4().hex}",
        row_count=report["total_rows"],
        column_count=report["total_columns"],
        status="inspected",
        user_id=user_id,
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
                missing_count=report["missing_values"][column_name],
                database_column_name=database_columns[position - 1]
            )

            dataset.columns.append(column)

        db.flush()

        dataset.table_name = f"dataset_{dataset.dataset_id:06d}"


    except Exception:
        db.rollback()
        raise

    return dataset


def normalize_column_name(col_name: str) ->str:
    normalized = col_name.lower()
    normalized = re.sub(r"[^a-z0-9]+", "_", normalized)
    normalized = normalized.strip("_")

    return normalized or "unnamed_column"


def make_unique_column_names(columns: list[str]) -> list[str]:
    used_names = set()
    unique_names = []

    for column in columns:
        name = normalize_column_name(column)
        candidate = name
        counter = 2

        while candidate in used_names:
            candidate = f"{name}_{counter}"
            counter += 1

        used_names.add(candidate)
        unique_names.append(candidate)

    return unique_names


def build_column_mapping(
        columns: list[str]
) -> dict[str, str]:

    unique_names = make_unique_column_names(columns)

    column_mapping = {}

    for original_name, database_name in zip(columns, unique_names):
        column_mapping[original_name] = database_name

    return column_mapping


def map_pandas_types(
        series: pd.Series, column_name: str
):
    name = column_name.lower()

    # Detect date columns
    if "date" in name or name.endswith("_at"):
        parsed_dates = pd.to_datetime(series, errors="coerce")

        if parsed_dates.notna().sum() == series.notna().sum():
            has_time = (
                parsed_dates.dropna().dt.time
                != pd.Timestamp("00:00:00").time()
            ).any()

            return DateTime if has_time else Date

    # Detect Monetary columns
    money_keywords = (
        "price", "amount", "revenue", "cost",
        "salary", "total", "profit"
    )

    if any(keyword in name for keyword in money_keywords):
        return Numeric(14, 2)

    # Detect boolean columns
    if pd.api.types.is_bool_dtype(series):
        return Boolean

    # Detect integers, including nullable whole numbers
    if pd.api.types.is_integer_dtype(series):
        return Integer

    if pd.api.types.is_float_dtype(series):
        values = series.dropna()

        if (values % 1 == 0).all():
            return Integer

        return Numeric(14, 4)

    # Default to text
    return Text()


def build_dynamic_table(
        df: pd.DataFrame,
        table_name: str
):
    metadata = MetaData()

    original_columns = df.columns.tolist()

    database_columns = make_unique_column_names(original_columns)

    columns = []

    for position, (original_name, database_name) in enumerate(
        zip(original_columns, database_columns)
    ):
        series = df.iloc[:, position]

        sql_type = map_pandas_types(
            series,
            original_name
        )

        columns.append(
            Column(database_name, sql_type)
        )

    dynamic_table = Table(
        table_name,
        metadata,
        *columns,
        schema="uploaded_data"
    )

    return dynamic_table, metadata, database_columns


def load_csv(file_content: bytes) -> pd.DataFrame:
    try:
        df = pd.read_csv(BytesIO(file_content))

    except pd.errors.EmptyDataError:
        raise CSVValidationError("The CSV file is empty.$08$")

    except pd.errors.ParserError:
        raise CSVValidationError(
            "The CSV file has an invalid structure."
        )

    except UnicodeDecodeError:
        raise CSVValidationError(
            "The CSV must use a supported text encoding."
        )

    if df.empty:
        raise CSVValidationError(
            "The CSV file contains no data rows."
        )

    if len(df.columns) == 0:
        raise CSVValidationError(
            "The CsV file has no columns."
        )

    return df


def load_excel(file_content: bytes, extension: str) -> pd.DataFrame:
    """Load the first worksheet from an Excel workbook"""

    engine_by_extension = {
        ".xlsx": "openpyxl",
        ".xls": "xlrd",
    }

    engine = engine_by_extension.get(extension.lower())

    if engine is None:
        raise CSVValidationError(
            "Unsupported Excel format. Use .xlsx or .xls."
        )

    try:
        df = pd.read_excel(
            BytesIO(file_content),
            engine=engine,
            sheet_name=0,
        )

    except ImportError:
        raise CSVValidationError(
            f"The required Excel reader '{engine}' is not installed."
        )

    except (ValueError, OSError, zipfile.BadZipFile):
        raise CSVValidationError(
            "The Excel file is invalid, corrupted, or cannot be read."
        )

    except Exception as error:
        raise CSVValidationError(
            f"Unable to read the Excel workbook: {type(error).__name__}."
        )

    if df.empty:
        raise CSVValidationError(
            "The Excel worksheet contains no data rows."
        )

    if len(df.columns) == 0:
        raise CSVValidationError(
            "The Excel worksheet has no columns."
        )

    return df


def load_dataset(file_content: bytes, filename: str) -> pd.DataFrame:
    """Load a supported CSV or Excel file into a Dataframe"""

    extension = filename.lower().rsplit(".", 1)[-1]

    if extension == "csv":
        return load_csv(file_content)

    if extension in {"xlsx", "xls"}:
        return load_excel(file_content, f".{extension}")

    raise CSVValidationError(
        "Unsupported file format. Upload CSV, XLSX, or XLS."
    )


def inspect_dataframe(df: pd.DataFrame) -> dict:
    return {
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

def inspect_csv(file_content: bytes) -> dict:
    df = load_csv(file_content)
    return inspect_dataframe(df)


def iter_record_batches(
        df: pd.DataFrame,
        database_columns: list[str],
        batch_size: int = 1000
):
    """Yield converted database records in manageable batches"""

    if len(database_columns) != len(df.columns):
        raise ValueError("Database columns do not match Dataframe columns.")

    # Infer each column's type only once
    columns_specs = []

    for position, database_name in enumerate(database_columns):
        original_name = df.columns[position]
        series = df.iloc[:, position]
        sql_type = map_pandas_types(series, original_name)

        if sql_type is Date:
            kind = "date"
        elif sql_type is DateTime:
            kind = "datetime"
        elif isinstance(sql_type, Numeric):
            kind = "numeric"
        elif sql_type is Integer:
            kind = "integer"
        else:
            kind = "other"

        columns_specs.append((database_name, kind))

    batch = []

    for row in df.itertuples(index=False, name=None):
        record = {}

        for position,(database_name, kind) in enumerate(columns_specs):
            value = row[position]

            if pd.isna(value):
                value = None
            elif kind == "date":
                value = pd.to_datetime(value).date()
            elif kind == "datetime":
                value = pd.to_datetime(value).to_pydatetime()
            elif kind == "numeric":
                value = Decimal(str(value))
            elif kind == "integer":
                value = int(value)

            record[database_name] = value

        batch.append(record)

        if len(batch) >= batch_size:
            yield batch
            batch = []

    if batch:
        yield batch


def prepare_records(
        df: pd.DataFrame,
        database_columns: list[str]
) -> list[dict]:
    """Return all converted records: Useful for tests and smaller datasets"""

    return [
        record
        for batch in iter_record_batches(df, database_columns)
        for record in batch
    ]


def store_dataset(
        db: Session,
        filename: str,
        df: pd.DataFrame,
        report: dict,
        user_id: int,
) -> Dataset:

    stage_started = time.perf_counter()
    total_started = time.perf_counter()

    database_columns = make_unique_column_names(
        df.columns.tolist()
    )

    try:
        # Register dataset metadata
        dataset = register_dataset(
            db=db,
            filename=filename,
            report=report,
            database_columns=database_columns,
            user_id=user_id
        )

        logger.info(
            "Upload dataset_id=%s stage=metadata_registration duration=%.2fs",
            dataset.dataset_id,
            time.perf_counter() - stage_started
        )

        stage_started = time.perf_counter()

        # Build it's physical PostgreSQL table
        dynamic_table, metadata, database_columns = (
            build_dynamic_table(
                df,
                dataset.table_name
            )
        )

        # Create table using the session's connection
        connection = db.connection()

        dynamic_table.create(
            bind=connection,
            checkfirst=False
        )

        logger.info(
            "Upload dataset_id=%s stage=table_creation duration=%.2fs",
            dataset.dataset_id,
            time.perf_counter() - stage_started
        )

        stage_started = time.perf_counter()

        # Bulk insert records using PostgreSQL COPY
        connection = db.connection()

        raw_connection = connection.connection.driver_connection

        preparer = connection.dialect.identifier_preparer

        qualified_table = (
            f"{preparer.quote_schema(dynamic_table.schema)}."
            f"{preparer.quote(dynamic_table.name)}"
        )

        quoted_columns = ", ".join(
            preparer.quote(column)
            for column in database_columns
        )

        copy_sql = (
            f"COPY {qualified_table} ({quoted_columns}) FROM STDIN"
        )

        with raw_connection.cursor().copy(copy_sql) as copy:
            for batch in iter_record_batches(
                df,
                database_columns,
                batch_size=1000
            ):
                for record in batch:
                    copy.write_row(
                        tuple(record[column] for column in database_columns)
                    )

        logger.info(
            "Upload dataset_id=%s stage=record_insertion duration=%.2fs",
            dataset.dataset_id,
            time.perf_counter() - stage_started
        )

        stage_started = time.perf_counter()

        # Update dataset status
        dataset.status = "stored"

        # Commit metadata, table and rows together
        db.commit()
        db.refresh(dataset)

        logger.info(
            "Upload dataset_id=%s stage=commit duration=%.2fs rows=%s",
            dataset.dataset_id,
            time.perf_counter() - stage_started,
            len(df)
        )

        logger.info(
            "Upload dataset_id=%s stage=complete total_duration=%.2fs rows=%s",
            dataset.dataset_id,
            time.perf_counter() - total_started,
            len(df)
        )

        return dataset

    except Exception:
        db.rollback()
        raise


def delete_dataset(db: Session, dataset_id: int) -> dict:
    """Delete a dataset, its physical table, metadata and query history."""

    dataset = db.get(Dataset, dataset_id)

    if dataset is None:
        raise ValueError("Dataset not found.")

    # Verify that the table name matches the expected dataset ID.
    expected_table_name = f"dataset_{dataset_id:06d}"

    if dataset.table_name != expected_table_name:
        raise ValueError("Dataset table name is invalid.")

    try:
        connection = db.connection()

        # Delete this dataset's query history.
        db.execute(
            delete(QueryHistory).where(
                QueryHistory.dataset_id == dataset_id
            )
        )

        # Drop the physical PostgreSQL table.
        dynamic_table = Table(
            dataset.table_name,
            MetaData(),
            schema="uploaded_data"
        )

        dynamic_table.drop(
            bind=connection,
            checkfirst=True
        )

        # Delete dataset metadata.
        # DatasetColumn records are deleted through ORM cascading.
        db.delete(dataset)

        db.commit()

        return {
            "dataset_id": dataset_id,
            "filename": dataset.original_filename,
            "message": "Dataset deleted successfully."
        }

    except Exception:
        db.rollback()
        raise





sales = {"date": ["2026-12-01", "2026-12-02", "2026-12-03",
         "2026-12-04", "2026-12-05"],
"product": ["Laptop", "Mouse", "Keyboard",
            "Laptop", "Mouse"],
"quantity": [2, 5, 3, 2, None],
"unit_price": [80000, 1500, 4500, 80000, 1500]
}


df = pd.DataFrame(sales)


from backend.app.database.session import SessionLocal


if __name__ == "__main__":
    sample_csv = df.to_csv(index=False).encode("utf-8")

    loaded_df = load_csv(sample_csv)
    report = inspect_dataframe(loaded_df)

    db = SessionLocal()

    try:
        dataset = store_dataset(
            db=db,
            filename="sales.csv",
            df=loaded_df,
            report=report
        )

        print("Dataset stored successfully!")
        print("Dataset ID:", dataset.dataset_id)
        print("Table name:", dataset.table_name)
        print("Status:", dataset.status)

    except Exception as error:
        print("Storage failed:", error)

    finally:
        db.close()