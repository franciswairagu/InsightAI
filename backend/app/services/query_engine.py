from sqlalchemy.orm import Session

from backend.app.services.query_service import get_dataset_schema
from backend.app.services.llm_service import generate_sql, generate_answer
from backend.app.services.sql_validator import validate_sql
from backend.app.services.query_executor import execute_sql
from backend.app.services.analytics_service import analyze_results
from backend.app.services.query_history_service import save_query_history

class UnanswerableQuestionError(Exception):
    pass


def prepare_query(
        db: Session,
        dataset_id: int,
        question: str,
)-> dict:

    # Retrieve the selected dataset's schema 
    dataset_schema = get_dataset_schema(db, dataset_id)

    # Ask Gemini to genearte SQL 
    generated = generate_sql(question, dataset_schema)
    # print("\nDEBUG GENERATED RESULT")
    # print(generated)

    # Check whether the question is answerable  
    if not generated["answerable"]:
        raise UnanswerableQuestionError(
            "This question cannot be answered using the selected dataset."
        )

    # Validate the generated SQL 
    validated_sql = validate_sql(
        generated["sql"],
        dataset_schema
    )

    # Execute SQL 
    execution_result = execute_sql(validated_sql)

    # Analyze results 
    visualization = analyze_results(
        execution_result,
        question=question
    )

    answer = generate_answer(
        question=question,
        explanation=generated["explanation"],
        results=execution_result
    )

    saved_query = save_query_history(
        db=db,
        dataset_id=dataset_id,
        question=question,
        sql_query=validated_sql,
        explanation=generated["explanation"],
        answer=answer,
        results=execution_result,
        visualization=visualization
    )

    # Return the prepared query 
    return {
        "query_id": saved_query.id,
        "dataset_id": dataset_id,
        "question": question,
        "sql": validated_sql,
        "explanation": generated.get(
            "explanation",
            generated.get("explainable", "")
        ),
        "answer": answer,
        "results": execution_result,
        "visualization": visualization,
        "created_at": saved_query.created_at
    }