import uuid 

import pytest
from sqlalchemy import Column as SAColumn, MetaData, Table

from backend.app.database.connection import engine
from backend.app.database.session import SessionLocal
from backend.app.database.dataset_models import Dataset, DatasetColumn


@pytest.fixture
def profiling_dataset_factory():
    db = SessionLocal()
    created_datasets = []

    def create_dataset(columns, rows):
        table_name = f"test_profile_{uuid.uuid4().hex[:12]}"

        metadata = MetaData()

        table = Table(
            table_name,
            metadata,
            *[
                SAColumn(database_name, sql_type, nullable=True)
                for database_name, original_name, sql_type in columns
            ],
            schema="uploaded_data"
        )

        table.create(bind=engine)

        dataset = Dataset(
            original_filename=f"{table_name}.csv",
            table_name=table_name,
            row_count=len(rows),
            column_count=len(columns),
            status="stored"
        )

        try:
            db.add(dataset)
            db.flush()

            for index, (database_name, original_name, sql_type) in enumerate(columns):
                missing_count = sum(
                    1 for row in rows
                    if row.get(database_name) is None
                )

                db.add(
                    DatasetColumn(
                        dataset_id=dataset.dataset_id,
                        column_name=original_name,
                        database_column_name=database_name,
                        inferred_type=str(sql_type),
                        ordinal_position=index + 1,
                        missing_count=missing_count,
                    )
                )

            if rows:
                db.execute(table.insert(), rows)

            db.commit()

            created_datasets.append((dataset.dataset_id, table))

            return dataset.dataset_id

        except Exception:
            db.rollback()
            table.drop(bind=engine, checkfirst=True)
            raise

    yield create_dataset

    for dataset_id, table in created_datasets:
        try:
            dataset = db.get(Dataset, dataset_id)

            if dataset:
                db.delete(dataset)
                db.commit()
        except Exception:
            db.rollback()
        finally:
            table.drop(bind=engine, checkfirst=True)

    db.close()