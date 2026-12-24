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

    print("\nNUMERIC HISTOGRAMS")

    for column in result["columns"]:
        if column["column_type"] == "numeric":
            print(f"\n{column['column_name']}")
            print(column["histogram"])

    print("\nGENERATED INSIGHTS")

    for insight in result["insights"]:
        print(f"\n[{insight['severity'].upper()}] {insight['title']}")
        print(insight["description"])
finally:
    db.close()