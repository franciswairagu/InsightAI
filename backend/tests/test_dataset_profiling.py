from backend.app.database.dependancies import get_db
from backend.app.services.dataset_profiling_service import profile_dataset


db = next(get_db())

try:
    result = profile_dataset(db, 19)

    print("\nDATASET PROFILE")
    print("=" * 50)

    print("\nOVERVIEW")
    print(result["overview"])

    print("\nDATA QUALITY")
    print(result["data_quality"])

    print("\nCOLUMN PROFILES")

    for column in result["columns"]:
        print(f"\nColumn: {column['column_name']}")
        print(f"Type: {column['column_type']}")
        print(f"Missing: {column['missing_count']}")
        print(f"Distinct: {column['distinct_count']}")
        print(f"Statistics: {column['statistics']}")
        print(f"Top values: {column['top_values']}")

finally:
    db.close()