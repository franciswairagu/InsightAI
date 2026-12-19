from sqlalchemy import select


from backend.app.database.session import SessionLocal
from backend.app.database.dataset_models import Dataset
from backend.app.services.query_service import (
    get_dataset_schema,
    DatasetSchemaError,
    DatasetNotFoundError
)

def test_schema_retrieval():
    db = SessionLocal()

    try:
        # Find the latest successfully stored dataset 
        query = (
            select(Dataset)
            .where(Dataset.status == "stored")
            .order_by(Dataset.dataset_id.desc())
        )

        dataset = db.scalars(query).first()

        if dataset is None:
            print("No stored datasets found")
            return

        schema = get_dataset_schema(
            db,
            dataset.dataset_id
        )

        print("\nRETRIEVED DATASET SCHEMA")
        print(schema)

    except (DatasetNotFoundError, DatasetSchemaError) as error:
        print("Schema retrieval failed:", error)


    finally:
        db.close()


if __name__ == "__main__":
    test_schema_retrieval()