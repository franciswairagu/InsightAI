from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from backend.app.database.connection import engine


class QueryExecutionError(Exception):
    pass


QUERY_TIMEOUT_MS = 5000


def execute_sql(sql: str) -> dict:
    """
    Execute validated SQL in a  read-only PostgreSQL transaction"""

    if not sql or not sql.strip():
        raise Queryexecutionerror(
            "SQL query cannot be empty."
        )

    try:
        with engine.connect() as connection:
            with connection.begin():

                # Make the transaction read-only 
                connection.exec_driver_sql(
                    "SET TRANSACTION READ ONLY"
                )

                # Prevent queries from running indefinitely 
                connection.exec_driver_sql(
                    f"SET LOCAL statement_timeout = '{QUERY_TIMEOUT_MS}ms'"
                )

                # Execute th validated query 
                result = connection.execute(text(sql))

                columns = list(result.keys())

                rows = [
                    dict(row)
                    for row in result.mappings().all()
                ]

                return {
                    "columns": columns,
                    "rows": rows,
                    "row_count": len(rows)
                }

    except SQLAlchemyError as error:
        raise Queryexecutionerror(
            "PostgreSQL could not execute the query."
        ) from error
    