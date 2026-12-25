import pytest
from pydantic import ValidationError

from backend.app.schemas.dataset import (
    DatasetProfileResponse,
    DatasetQualityRecommendation,
)


def test_quality_recommendation_schema():
    recommendation = DatasetQualityRecommendation(
        category="missing_values",
        priority="high",
        column_name="Cabin",
        title="Review missing values",
        description="Cabin has a high percentage of missing values.",
        suggested_action="Assess whether the column is useful before deciding how to handle it.",
    )

    assert recommendation.priority == "high"
    assert recommendation.column_name == "Cabin"


def test_dataset_profile_response_includes_recommendations():
    profile = DatasetProfileResponse(
        dataset_id=19,
        filename="titanic.csv",
        overview={
            "row_count": 891,
            "column_count": 12,
            "duplicate_rows": 0,
        },
        data_quality={
            "missing_values": 866,
            "completeness_percentage": 91.9,
        },
        columns=[],
        recommendations=[
            {
                "category": "missing_values",
                "priority": "high",
                "column_name": "Cabin",
                "title": "Review missing values",
                "description": "Cabin has many missing values.",
                "suggested_action": "Assess the column's usefulness.",
            }
        ],
    )

    assert len(profile.recommendations) == 1
    assert profile.recommendations[0].column_name == "Cabin"
    assert profile.recommendations[0].priority == "high"


def test_recommendations_default_to_empty_list():
    profile = DatasetProfileResponse(
        dataset_id=19,
        filename="titanic.csv",
        overview={
            "row_count": 891,
            "column_count": 12,
            "duplicate_rows": 0,
        },
        data_quality={
            "missing_values": 0,
            "completeness_percentage": 100.0,
        },
        columns=[],
    )

    assert profile.recommendations == []