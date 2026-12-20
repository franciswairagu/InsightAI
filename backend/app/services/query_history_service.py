from fastapi.encoders import jsonable_encoder
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.database.query_models import QueryHistory


def save_query_history(
        db: Session,
        dataset_id: int,
        question: str,
        sql_query: str,
        explanation: str,
        answer: str,
        results: dict,
        visualization: dict
) -> QueryHistory:

    history = QueryHistory(
        dataset_id=dataset_id,
        question=question,
        sql_query=sql_query,
        explanation=explanation,
        answer=answer,
        results=jsonable_encoder(results),
        visualization=jsonable_encoder(visualization)
    )

    try: 
        db.add(history)
        db.commit()
        db.refresh(history)
        return history

    except Exception:
        db.rollback()
        raise

def get_dataset_query_history(
        db: Session,
        dataset_id: int,
        limit: int = 20,
        offset: int = 0,
) -> list[QueryHistory]:

    statement = (
        select(QueryHistory)
        .where(QueryHistory.dataset_id == dataset_id)
        .order_by(QueryHistory.created_at.desc())
        .limit(limit)
        .offset(offset)
    )

    return list(db.scalars(statement).all())


def get_query_by_id(
        db: Session,
        query_id: int,
) -> QueryHistory | None:

    return db.get(QueryHistory, query_id)