import logging
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from backend.app.database.connection import engine


class QueryExecutionError(Exception):
    """Raised when a validated SQL query cannot be executed."""

logger = logging.getLogger(__name__)

QUERY_TIMEOUT_MS = 5000


def execute_sql(sql: str) -> dict:
    """
    Execute validated SQL in a read-only PostgreSQL transaction.
    """

    if not sql or not sql.strip():
        raise QueryExecutionError("SQL query cannot be empty.")

    try:
        with engine.connect() as connection:
            with connection.begin():

                # Enforce read-only access for this transaction.
                connection.exec_driver_sql(
                    "SET TRANSACTION READ ONLY"
                )

                # Limit execution time to prevent expensive queries.
                connection.execute(
                    text(
                        "SELECT set_config("
                        "'statement_timeout', :timeout, true"
                        ")"
                    ),
                    {"timeout": f"{QUERY_TIMEOUT_MS}ms"}
                )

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
        logger.exception("SQL query execution failed")
        # Keep database internals out of API responses.
        raise QueryExecutionError(
            "The database could not execute this query. "
            "Try simplifying your question."
        ) from error
