from backend.app.database.session import SessionLocal
from backend.app.database.dataset_models import Dataset
from backend.app.services.query_service import get_dataset_schema
from backend.app.services.llm_service import generate_sql


def test_sql_generation():
    db = SessionLocal()

    try:
        dataset = db.get(Dataset, 6)

        if dataset is None:
            print("Dataset not found")
            return

        schema = get_dataset_schema(
            db, dataset.dataset_id
        )

        result = generate_sql(
            question="How many records does each product have?",
            dataset_schema=schema
        )

        print("\nGEMINI RESPONSE")
        print(result)

    finally:
        db.close()

if __name__ == "__main__":
    test_sql_generation()