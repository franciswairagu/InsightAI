from sqlglot import parse, exp
from sqlglot.errors import ParseError

class SQLValidationError(Exception):
    pass

MAX_RESULT_LIMIT = 100

def validate_sql(sql: str, dataset_schema: dict) -> str:
    """
    Validate generated SQL before it can be executed.
    Only allows SELECT queries aganist the selected dataset.
    """

    if not sql or not sql.strip():
        raise SQLValidationError("SQL query cannot be empty.")

    try:
        statements = [
            statement
            for statement in parse(sql, read="postgres")
            if statement is not None
        ]

    except ParseError as error:
        raise SQLValidationError("Invalid PostgreSQL syntax.") from error

    # Allow exactly one sql statement 
    if len(statements) != 1:
        raise SQLValidationError(
            "Only one SQL statement is allowed"
        )

    query = statements[0]

    # Only allow SELECT 
    if not isinstance(query, exp.Select):
        raise SQLValidationError(
            "Only SELECT queries are allowed"
        )

    # Prevent SELECT INTO 
    if query.args.get("into") is not None:
        raise SQLValidationError(
            "SELECT INTO is not allowed."
        )

    # Restrict table access 
    allowed_table = dataset_schema["table_name"]
    allowed_schema = dataset_schema["schema"]

    referenced_tables = list(query.find_all(exp.Table))

    if not referenced_tables:
        raise SQLValidationError(
            "Query must reference the selected dataset."
        )

    for table in referenced_tables:
        if (
            table.name != allowed_table
            or table.db != allowed_schema
            or table.catalog
        ):
            raise SQLValidationError(
                "Query references an unauthorized table."
            )

    # Enforce maximum result limit 
    limit = query.args.get("limit")

    if limit is None:
        query = query.limit(MAX_RESULT_LIMIT)
    else:
        limit_value = limit.expression

        if(
            not isinstance(limit_value, exp.Literal)
            or not limit_value.is_int
        ):
            raise SQLValidationError(
                "LIMIT musty be a positive integer."
            )

        requested_limit = int(limit_value.this)

        if requested_limit <= 0:
            raise SQLValidationError(
                "LIMIT must be positive."
            )

        if requested_limit > MAX_RESULT_LIMIT:
            limit.set(
                "expression",
                exp.Literal.number(MAX_RESULT_LIMIT)
            )

    # Return validated SQL 
    return query.sql(dialect="postgres")