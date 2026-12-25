import pytest

from sqlalchemy import Integer, String

from backend.app.database.session import SessionLocal
from backend.app.services.dataset_profiling_service import profile_dataset


@pytest.mark.integration
def test_all_null_numeric_column(profiling_dataset_factory):
    dataset_id = profiling_dataset_factory(
        columns=[
            ("amount", "Amount", Integer),
        ],
        rows=[
            {"amount": None},
            {"amount": None},
            {"amount": None}
        ],
    )

    db = SessionLocal()

    try:
        profile = profile_dataset(db, dataset_id)

        column = profile["columns"][0]

        assert column["missing_count"] == 3
        assert column["distinct_count"] == 0
        assert column["statistics"]["mean"] is None 
        assert column["statistics"]["skewness"] is None 
        assert column["histogram"] == []

    finally:
        db.close()


@pytest.mark.integration
def test_constant_numeric_columns(profiling_dataset_factory):
    dataset_id = profiling_dataset_factory(
        columns=[
            ("score", "Score", Integer),
        ],
        rows=[
            {"score": 10},
            {"score": 10},
            {"score": 10}
        ],
    )

    db = SessionLocal()

    try:
        profile = profile_dataset(db, dataset_id)

        column = profile["columns"][0]

        assert column["distinct_count"] == 1
        assert column["statistics"]["mean"] == 10
        assert column["statistics"]["skewness"] is None
        assert column["statistics"]["outlier_count"] == 0
        assert len(column["histogram"]) == 1
        assert column["histogram"][0]["count"] == 3

    finally:
        db.close()

@pytest.mark.integration
def test_constant_categorical_column(profiling_dataset_factory):
    dataset_id = profiling_dataset_factory(
        columns=[
            ("status", "Status", String),
        ],
        rows=[
            {"status": "active"},
            {"status": "active"},
            {"status": "active"},
        ],
    )

    db = SessionLocal()

    try:
        profile = profile_dataset(db, dataset_id)

        column = profile["columns"][0]

        assert column["column_type"] == "categorical"
        assert column["distinct_count"] == 1
        assert column["top_values"][0]["value"] == "active"
        assert column["top_values"][0]["count"] == 3

    finally:
        db.close()


@pytest.mark.integration
def test_empty_dataset_with_numeric_column(profiling_dataset_factory):
    dataset_id = profiling_dataset_factory(
        columns=[
            ("quantity", "Quantity", Integer),
        ],
        rows=[],
    )

    db = SessionLocal()

    try:
        profile = profile_dataset(db, dataset_id)

        assert profile["overview"]["row_count"] == 0
        assert profile["overview"]["column_count"] == 1
        assert profile["data_quality"]["completeness_percentage"] == 100.0

        column = profile["columns"][0]

        assert column["distinct_count"] == 0
        assert column["statistics"]["mean"] is None
        assert column["histogram"] == []

    finally:
        db.close()


@pytest.mark.integration
def test_numeric_column_with_one_valid_observation(
    profiling_dataset_factory,
):
    dataset_id = profiling_dataset_factory(
        columns=[
            ("quantity", "Quantity", Integer),
        ],
        rows=[
            {"quantity": 42},
            {"quantity": None},
        ],
    )

    db = SessionLocal()

    try:
        profile = profile_dataset(db, dataset_id)

        column = profile["columns"][0]

        assert column["missing_count"] == 1
        assert column["distinct_count"] == 1
        assert column["statistics"]["mean"] == 42
        assert column["statistics"]["skewness"] is None
        assert column["histogram"][0]["count"] == 1

    finally:
        db.close()
