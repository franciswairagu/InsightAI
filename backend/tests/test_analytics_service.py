from backend.app.services.analytics_service import analyze_results

def test_analyze_results():
    results = {
        "columns": ["product_name", "record_count"],
        "rows": [
            {"product_name": "keyboard", "record_count": 1},
            {"product_name": "Mouse", "record_count": 1},
            {"product_name": "Laptop", "record_count": 1}
        ],
        "row_count": 3
    }

    analysis = analyze_results(
        results,
        question="Show the distribution of records by product"
    )

    print("\nANALYTICS RESULTS")
    print(analysis)

    assert analysis["chart_type"] =="pie"
    assert analysis["x_column"] == "product_name"
    assert analysis["y_column"] == "record_count"


if __name__ == "__main__":
    test_analyze_results()