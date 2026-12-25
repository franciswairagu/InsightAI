
from sqlalchemy.orm import Session

from backend.app.services.query_service import get_dataset_schema
from backend.app.services.llm_service import generate_sql, generate_answer
from backend.app.services.llm_providers.gemini import SQLGenerationError
from backend.app.services.sql_validator import validate_sql
from backend.app.services.query_executor import execute_sql
from backend.app.services.analytics_service import analyze_results
from backend.app.services.query_history_service import save_query_history


class UnanswerableQuestionError(Exception):
    pass


class QueryHistorySaveError(Exception):
    pass


def prepare_query(
    db: Session,
    dataset_id: int,
    question: str,
) -> dict:

    dataset_schema = get_dataset_schema(db, dataset_id)

    generated = generate_sql(question, dataset_schema)

    if not isinstance(generated, dict):
        raise SQLGenerationError(
            "The AI provider returned an invalid response."
        )

    answerable = generated.get("answerable")
    sql = generated.get("sql")
    explanation = generated.get("explanation", "")

    if not isinstance(answerable, bool):
        raise SQLGenerationError(
            "The AI provider returned an invalid answerability value."
        )

    if not answerable:
        raise UnanswerableQuestionError(
            "This question cannot be answered using the selected dataset."
        )

    if not isinstance(sql, str) or not sql.strip():
        raise SQLGenerationError(
            "The AI provider did not return a valid SQL query."
        )

    if not isinstance(explanation, str):
        raise SQLGenerationError(
            "The AI provider returned an invalid SQL explanation."
        )

    validated_sql = validate_sql(sql, dataset_schema)

    execution_result = execute_sql(validated_sql)

    visualization = analyze_results(
        execution_result,
        question=question
    )

    answer = generate_answer(
        question=question,
        explanation=explanation,
        results=execution_result
    )

    try:
        saved_query = save_query_history(
            db=db,
            dataset_id=dataset_id,
            question=question,
            sql_query=validated_sql,
            explanation=explanation,
            answer=answer,
            results=execution_result,
            visualization=visualization
        )
    except Exception as e:
        db.rollback()
        raise QueryHistorySaveError(
            "The query succeeded, but its history could not be saved."
        ) from e

    return {
        "query_id": saved_query.id,
        "dataset_id": dataset_id,
        "question": question,
        "sql": validated_sql,
        "explanation": explanation,
        "answer": answer,
        "results": execution_result,
        "visualization": visualization,
        "created_at": saved_query.created_at
    }
