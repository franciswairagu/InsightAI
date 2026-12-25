import pytest

from backend.app.database.session import SessionLocal
from backend.app.services.query_engine import prepare_query


@pytest.mark.integration
def test_prepare_query():
    db = SessionLocal()

    try:
        result = prepare_query(
            db=db,
            dataset_id=6,
            question="How many records does each product have?"
        )

        assert result is not None
        assert result["sql"]
        assert result["answer"]
        assert result["results"] is not None

        print("\nPREPARED QUERY")
        print(result)

    finally:
        db.close()