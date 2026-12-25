
from sqlglot import parse, exp
from sqlglot.errors import ParseError


class SQLValidationError(Exception):
    pass


MAX_RESULT_LIMIT = 100

BLOCKED_FUNCTIONS = {
    "pg_sleep",
    "pg_read_file",
    "pg_read_binary_file",
    "pg_ls_dir",
    "pg_stat_file",
    "pg_logfile_rotate",
    "pg_terminate_backend",
    "pg_cancel_backend",
    "pg_reload_conf",
    "pg_rotate_logfile",
    "lo_import",
    "lo_export",
    "dblink",
    "dblink_exec",
    "set_config",
}


BLOCKED_EXPRESSIONS = (
    exp.Insert,
    exp.Update,
    exp.Delete,
    exp.Drop,
    exp.Create,
    exp.Alter,
    exp.Command,
    exp.Copy,
)


def validate_sql(sql: str, dataset_schema: dict) -> str:
    """
    Validate generated SQL before execution.
    Only read-only SELECT queries against the selected
    dataset are permitted.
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
        raise SQLValidationError(
            "Invalid PostgreSQL syntax."
        ) from error

    if len(statements) != 1:
        raise SQLValidationError(
            "Only one SQL statement is allowed."
        )

    query = statements[0]

    if not isinstance(query, exp.Select):
        raise SQLValidationError(
            "Only SELECT queries are allowed."
        )

    if query.args.get("into") is not None:
        raise SQLValidationError(
            "SELECT INTO is not allowed."
        )

    # Reject write or schema-modification expressions,
    # including expressions nested inside subqueries.
    for expression in query.walk():
        if isinstance(expression, BLOCKED_EXPRESSIONS):
            raise SQLValidationError(
                "Write and schema modification operations are not allowed."
            )

    # Reject potentially dangerous PostgreSQL functions.
    for function in query.find_all(exp.Func):
        function_name = function.sql_name().lower()

        if isinstance(function, exp.Anonymous):
            function_name = function.name.lower()

        if function_name in BLOCKED_FUNCTIONS:
            raise SQLValidationError(
                "The query contains a restricted database function."
            )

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

    limit = query.args.get("limit")

    if limit is None:
        query = query.limit(MAX_RESULT_LIMIT)
    else:
        limit_value = limit.expression

        if (
            not isinstance(limit_value, exp.Literal)
            or not limit_value.is_int
        ):
            raise SQLValidationError(
                "LIMIT must be a positive integer."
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

    return query.sql(dialect="postgres")
