import re
import uuid
import pytest

from typing import Any, Literal
from datetime import datetime
from fastapi.testclient import TestClient
from sqlalchemy import delete, text

from backend.app.main import app
from backend.app.database.connection import engine
from backend.app.database.session import SessionLocal
from backend.app.database.dataset_models import Dataset
from backend.app.database.query_models import QueryHistory
from backend.app.services import query_engine
from backend.app.database.user_models import User
from backend.app.services.auth_service import create_access_token


pytestmark = pytest.mark.integration

@pytest.fixture
def client(test_user):
    token = create_access_token(test_user)

    with TestClient(app) as test_client:
        test_client.headers.update({
            "Authorization": f"Bearer {token}"
        })

        yield test_client


@pytest.fixture
def uploaded_dataset(client):
    csv_content = (
        "product, quantity\n"
        "Keyboard, 2\n"
        "Mouse, 3\n"
        "Monitor, 1\n"
    )

    response = client.post(
        "/api/v1/datasets/upload",
        files={
            "file": (
                "integration_sales.csv",
                csv_content.encode("utf-8"),
                "text/csv"
            )
        },
    )

    assert response.status_code == 201, response.text

    dataset = response.json()["dataset"]

    yield dataset

    # Remove test query history and dataset metadata 
    db = SessionLocal()

    try:
        db.execute(
            delete(QueryHistory).where(
                QueryHistory.dataset_id == dataset["dataset_id"]
            )
        )

        dataset_record = db.get(
            Dataset,
            dataset["dataset_id"]
        )

        if dataset_record:
            db.delete(dataset_record)

        db.commit()

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()

    # Remove the dynamically created PostgreSQL table.
    table_name = dataset["table_name"]

    assert re.fullmatch(r"[a-zA-Z0-9_]+", table_name)

    with engine.begin() as connection:
        connection.execute(
            text(
                f'DROP TABLE IF EXISTS uploaded_data."{table_name}" CASCADE'
            )
        )


@pytest.fixture
def test_user():
    db = SessionLocal()

    user = User(
        google_sub=f"test-{uuid.uuid4().hex}",
        email=f"test-{uuid.uuid4().hex}@example.com",
        full_name="Integration Test User"
    )

    try: 
        db.add(user)
        db.commit()
        db.refresh(user)

        yield user

    finally:
        if user.user_id is not None:
            db.delete(user)
            db.commit()

        db.close()


@pytest.fixture
def other_user():
    db = SessionLocal()
    user = User(
        google_sub=f"test-{uuid.uuid4().hex}",
        email=f"other-{uuid.uuid4().hex}@example.com",
        full_name="Other Integration User"
    )

    try:
        db.add(user)
        db.commit()
        db.refresh(user)

        yield user

    finally:
        db.delete(user)
        db.commit()
        db.close()

def test_complete_api_workflow(
    client,
    uploaded_dataset,
    monkeypatch
):
    dataset_id = uploaded_dataset["dataset_id"]
    table_name = uploaded_dataset["table_name"]

    # Replace Gemini with deterministic responses.
    # PostgreSQL execution and the rest of the pipeline remain real.
    def fake_generate_sql(question, dataset_schema):
        return {
            "answerable": True,
            "sql": (
                f'SELECT product, SUM(quantity) AS total_quantity '
                f'FROM "{dataset_schema["schema"]}"."{table_name}" '
                f'GROUP BY product ORDER BY product'
            ),
            "explanation": (
                "Calculate the total quantity for each product."
            ),
        }

    def fake_generate_answer(question, explanation, results):
        return (
            "Keyboard: 2 units, Mouse: 3 units, "
            "Monitor: 1 unit."
        )

    monkeypatch.setattr(
        query_engine,
        "generate_sql",
        fake_generate_sql
    )

    monkeypatch.setattr(
        query_engine,
        "generate_answer",
        fake_generate_answer
    )

    # 1. Retrieve dataset schema.
    schema_response = client.get(
        f"/api/v1/datasets/{dataset_id}/schema"
    )

    assert schema_response.status_code == 200

    schema_data = schema_response.json()
    print("ACTUAL SCHEMA:", schema_data["columns"])

    assert schema_data["table_name"] == table_name
    assert len(schema_data["columns"]) == 2

    # 2. Retrieve automatically generated dataset profile.
    profile_response = client.get(
        f"/api/v1/datasets/{dataset_id}/profile"
    )

    assert profile_response.status_code == 200

    # 3. Ask a question about the uploaded dataset.
    query_response = client.post(
        f"/api/v1/datasets/{dataset_id}/query",
        json={
            "question": (
                "What is the total quantity for each product?"
            )
        },
    )

    assert query_response.status_code == 200, query_response.text
    print("QUERY STATUS:", query_response.status_code)
    print("QUERY RESPONSE:", query_response.text)
    
    query_data = query_response.json()

    assert query_data["dataset_id"] == dataset_id
    assert query_data["query_id"] is not None
    assert query_data["answer"]
    assert query_data["sql"]
    assert query_data["results"]["row_count"] == 3
    assert query_data["visualization"] is not None

    # Confirm that PostgreSQL returned the expected data.
    returned_rows = query_data["results"]["rows"]

    quantities = {
        row["product"]: row["total_quantity"]
        for row in returned_rows
    }

    assert quantities == {
        "Keyboard": 2,
        "Mouse": 3,
        "Monitor": 1,
    }

    # 4. Retrieve query history.
    history_response = client.get(
        f"/api/v1/datasets/{dataset_id}/queries"
    )

    assert history_response.status_code == 200

    history_data = history_response.json()

    assert len(history_data["queries"]) == 1
    assert (
        history_data["queries"][0]["id"]
        == query_data["query_id"]
    )

    # 5. Retrieve the full query-history record.
    detail_response = client.get(
        f"/api/v1/queries/{query_data['query_id']}"
    )

    assert detail_response.status_code == 200

    detail_data = detail_response.json()

    assert detail_data["dataset_id"] == dataset_id
    assert detail_data["question"]
    assert detail_data["sql_query"]
    assert detail_data["results"]["row_count"] == 3


def test_upload_rejects_non_csv_files(client):
    response = client.post(
        "/api/v1/datasets/upload",
        files={
            "file": (
                "notes.txt",
                b"This is not a CSV file.",
                "text/plain",
            )
        },
    )

    assert response.status_code == 400


def test_missing_dataset_returns_404(client):
    missing_id = 2_000_000_000

    schema_response = client.get(
        f"/api/v1/datasets/{missing_id}/schema"
    )

    assert schema_response.status_code == 404

    query_response = client.post(
        f"/api/v1/datasets/{missing_id}/query",
        json={"question": "How many records are there?"},
    )

    assert query_response.status_code == 404


def test_query_engine_rejects_unsafe_sql(
    client,
    uploaded_dataset,
    monkeypatch
):
    dataset_id = uploaded_dataset["dataset_id"]

    def fake_unsafe_sql(question, dataset_schema):
        return {
            "answerable": True,
            "sql": (
                f'DELETE FROM "{dataset_schema["schema"]}".'
                f'"{dataset_schema["table_name"]}"'
            ),
            "explanation": "Attempt to delete records.",
        }

    monkeypatch.setattr(
        query_engine,
        "generate_sql",
        fake_unsafe_sql
    )

    response = client.post(
        f"/api/v1/datasets/{dataset_id}/query",
        json={"question": "Delete all records."},
    )

    assert response.status_code == 422
    assert "Only SELECT queries are allowed" in response.json()["detail"]

    # An invalid query must not be saved to history.
    history_response = client.get(
        f"/api/v1/datasets/{dataset_id}/queries"
    )

    assert history_response.status_code == 200
    assert history_response.json()["queries"] == []


def test_protected_dataset_endpoint_rejects_unauthenticated_user():
    with TestClient(app) as client:
        response = client.get("/api/v1/datasets")

        assert response.status_code == 401


def test_user_cannot_access_another_users_dataset(
        client,
        uploaded_dataset,
        other_user,
):
    token = create_access_token(other_user)

    with TestClient(app) as other_client:
        other_client.headers.update({
            "Authorization": f"Bearer {token}"
        })

        dataset_id = uploaded_dataset

        endpoints = [
            f"/api/v1/datasets/{dataset_id}"
            f"/api/v1/datasets/{dataset_id}/schema"
            f"/api/v1/datasets/{dataset_id}/profile"
        ]

        for endpoint in endpoints:
            response = other_client.get(endpoint)
            assert response.status_code == 404, (
                f"Expected 404 for {endpoint}, "
                f"recieved {response.status_code}"
            )


def test_user_cannot_access_another_users_query_history(
    client,
    uploaded_dataset,
    other_user,
    monkeypatch,
):
    dataset_id = uploaded_dataset["dataset_id"]

    # Mock query execution so this test focuses on access control.
    def fake_prepare_query(db, dataset_id, question):
        from types import SimpleNamespace

        return SimpleNamespace(
            dataset_id=dataset_id,
            query_id=999999,
            created_at=datetime.now(),
            question=question,
            sql="SELECT COUNT(*) FROM uploaded_data.dataset_000103",
            explanation="Count the rows in the dataset.",
            answer="The dataset contains 3 rows.",
            results={
                "columns": ["count"],
                "rows": [{"count": 3}],
                "row_count": 1,
            },
            visualization={
                "chart_type": None,
                "x_column": None,
                "y_column": None,
                "reason": "No visualization is required.",
            },
        )

    monkeypatch.setattr(
        "backend.app.api.routes.queries.prepare_query",
        fake_prepare_query,
    )

    response = client.post(
        f"/api/v1/datasets/{dataset_id}/query",
        json={"question": "How many rows are in this dataset?"},
    )

    assert response.status_code == 200, response.json()

    query_id = response.json()["query_id"]

    # Authenticate as another user.
    token = create_access_token(other_user)

    with TestClient(app) as other_client:
        other_client.headers.update({
            "Authorization": f"Bearer {token}"
        })

        response = other_client.get(
            f"/api/v1/queries/{query_id}"
        )

        assert response.status_code == 404


def test_user_cannot_delete_another_users_dataset(
        client,
        uploaded_dataset,
        other_user,
):
    dataset_id = uploaded_dataset["dataset_id"]

    token = create_access_token(other_user)

    with TestClient(app) as other_client:
        other_client.headers.update({
            "Authorization": f"Bearer {token}"
        })

        response = other_client.delete(
            f"/api/v1/datasets/{dataset_id}"
        )

        assert response.status_code == 404

    # Verify the original owner can still access the dataset 
    response = client.get(
        f"/api/v1/datasets/{dataset_id}"
    )

    assert response.status_code == 200