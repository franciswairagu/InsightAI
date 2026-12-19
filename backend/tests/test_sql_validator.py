from backend.app.services.sql_validator import (
    validate_sql,
    SQLValidationError
)

dataset_schema = {
    "table_name": "dataset_000006",
    "schema": "uploaded_data"
}

valid_query = """
SELECT product_name, COUNT(*) as record_count
FROM uploaded_data.dataset_000006
GROUP BY product_name
LIMIT 100
"""

print("VALID QUERY:")
print(validate_sql(valid_query, dataset_schema))

# Test unauthorized table 
try:
    validate_sql(
        "SELECT * FROM public.customers",
        dataset_schema 
    )

except SQLValidationError as error:
    print("\nUNAUTHORIZED TABLE BLOCK:")
    print(error)

# Test multiple statements 
try:
    validate_sql(
        "SELECT * FROM uploaded_data.dataset_000006; DROP TaBLE customers;",
        dataset_schema
    )

except SQLValidationError as error:
    print("\nMULTIPLE STATEMENTS BLOCKED:")
    print(error)


# Test write statement 
try:
    validate_sql(
        "DELETE FROM uploaded_data.dataset_000006",
        dataset_schema
    )

except SQLValidationError as error:
    print("\nWRITE QUERY BLOCKED:")
    print(error)