from backend.app.services.dataset_profiling_service import (
    _get_numeric_histogram,
)


def test_empty_numeric_column_returns_empty_histogram():
    histogram = _get_numeric_histogram(
        db=None,
        column=None,
        min_value=None,
        max_value=None,
    )

    assert histogram == []