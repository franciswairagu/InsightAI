from backend.app.database.session import SessionLocal
from backend.app.services.query_engine import prepare_query

db = SessionLocal()

try:
    result = prepare_query(
        db=db,
        dataset_id=6,
        question="How many records does each product have?"
    )

    print("\nPREPARED QUERY")
    print(result)

finally:
    db.close()