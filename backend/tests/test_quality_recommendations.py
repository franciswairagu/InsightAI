
from backend.app.services.dataset_profiling_service import (
    _generate_quality_recommendations,
)


def test_high_missing_values_generate_high_priority_recommendation():
    columns = [
        {
            "column_name": "Cabin",
            "column_type": "categorical",
            "missing_count": 687,
            "missing_percentage": 77.1,
            "distinct_count": 147,
            "statistics": {},
        }
    ]

    overview = {"row_count": 891, "duplicate_rows": 0}
    data_quality = {"completeness_percentage": 91.9}

    recommendations = _generate_quality_recommendations(
        columns, overview, data_quality
    )

    cabin_recommendations = [
        item for item in recommendations
        if item["column_name"] == "Cabin"
    ]

    assert len(cabin_recommendations) == 1
    assert cabin_recommendations[0]["priority"] == "high"
    assert "Assess usefulness" in cabin_recommendations[0]["title"]


def test_numeric_missing_values_recommend_median_when_skewed():
    columns = [
        {
            "column_name": "Age",
            "column_type": "numeric",
            "missing_count": 177,
            "missing_percentage": 19.9,
            "distinct_count": 88,
            "statistics": {
                "skewness": 0.8,
                "outlier_percentage": 1.54,
            },
        }
    ]

    overview = {"row_count": 891, "duplicate_rows": 0}
    data_quality = {"completeness_percentage": 91.9}

    recommendations = _generate_quality_recommendations(
        columns, overview, data_quality
    )

    age_recommendation = next(
        item for item in recommendations
        if item["column_name"] == "Age"
    )

    assert age_recommendation["priority"] == "medium"
    assert "median imputation" in age_recommendation["suggested_action"]


def test_outliers_generate_recommendation():
    columns = [
        {
            "column_name": "Fare",
            "column_type": "numeric",
            "missing_count": 0,
            "missing_percentage": 0,
            "distinct_count": 248,
            "statistics": {
                "skewness": 4.7793,
                "outlier_count": 116,
                "outlier_percentage": 13.02,
            },
        }
    ]

    overview = {"row_count": 891, "duplicate_rows": 0}
    data_quality = {"completeness_percentage": 100.0}

    recommendations = _generate_quality_recommendations(
        columns, overview, data_quality
    )

    fare_recommendations = [
        item for item in recommendations
        if item["column_name"] == "Fare"
    ]

    assert any(
        item["category"] == "outliers"
        and item["priority"] == "medium"
        for item in fare_recommendations
    )

    assert any(
        item["category"] == "distribution"
        for item in fare_recommendations
    )


def test_duplicate_rows_generate_recommendation():
    overview = {"row_count": 100, "duplicate_rows": 5}
    data_quality = {"completeness_percentage": 100.0}

    recommendations = _generate_quality_recommendations(
        [], overview, data_quality
    )

    assert len(recommendations) == 1
    assert recommendations[0]["category"] == "duplicates"
    assert recommendations[0]["priority"] == "medium"


def test_no_quality_issues_generate_no_recommendations():
    columns = [
        {
            "column_name": "Age",
            "column_type": "numeric",
            "missing_count": 0,
            "missing_percentage": 0,
            "distinct_count": 50,
            "statistics": {
                "skewness": 0.2,
                "outlier_count": 0,
                "outlier_percentage": 0,
            },
        }
    ]

    overview = {"row_count": 100, "duplicate_rows": 0}
    data_quality = {"completeness_percentage": 100.0}

    recommendations = _generate_quality_recommendations(
        columns, overview, data_quality
    )

    assert recommendations == []

def test_numeric_missing_values_allow_mean_or_median_when_not_skewed():
    columns = [
        {
            "column_name": "Age",
            "column_type": "numeric",
            "missing_count": 10,
            "missing_percentage": 10.0,
            "distinct_count": 50,
            "statistics": {
                "skewness": 0.2,
                "outlier_percentage": 1.0,
            },
        }
    ]

    recommendations = _generate_quality_recommendations(
        columns,
        {"row_count": 100, "duplicate_rows": 0},
        {"completeness_percentage": 90.0},
    )

    age_recommendation = next(
        item for item in recommendations
        if item["column_name"] == "Age"
    )

    assert "mean or median imputation" in age_recommendation["suggested_action"]


def test_low_cardinality_numeric_column_does_not_generate_outlier_recommendation():
    columns = [
        {
            "column_name": "Survived",
            "column_type": "numeric",
            "missing_count": 0,
            "missing_percentage": 0,
            "distinct_count": 2,
            "statistics": {
                "skewness": 1.5,
                "outlier_count": 20,
                "outlier_percentage": 10.0,
            },
        }
    ]

    recommendations = _generate_quality_recommendations(
        columns,
        {"row_count": 100, "duplicate_rows": 0},
        {"completeness_percentage": 100.0},
    )

    assert recommendations == []


def test_identifier_column_does_not_generate_outlier_recommendation():
    columns = [
        {
            "column_name": "PassengerId",
            "column_type": "numeric",
            "missing_count": 0,
            "missing_percentage": 0,
            "distinct_count": 100,
            "statistics": {
                "skewness": 2.0,
                "outlier_count": 10,
                "outlier_percentage": 10.0,
            },
        }
    ]

    recommendations = _generate_quality_recommendations(
        columns,
        {"row_count": 100, "duplicate_rows": 0},
        {"completeness_percentage": 100.0},
    )

    assert recommendations == []