from backend.app.services.query_executor import execute_sql

def test_query_execution():
    sql = """
            SELECT COUNT(*) AS record_count
            FROM uploaded_data.dataset_000006
    """

    result = execute_sql(sql)

    print("\nQuery EXECUTION RESULT")
    print("Columns:", result["columns"])
    print("Rows:", result["rows"])
    print("Row count:", result["row_count"])


if __name__ == "__main__":
    test_query_execution()