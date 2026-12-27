import logging
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from backend.app.database.dependancies import get_db
from backend.app.schemas.query import (
    QueryRequest, QueryResponse,
    QueryHistorySummary,
    QueryHistoryDetail,
    QueryHistoryListResponse
)
from backend.app.services.query_engine import (
    prepare_query,
    UnanswerableQuestionError,
    QueryHistorySaveError
)
from backend.app.services.query_service import (
    DatasetNotFoundError,
    DatasetSchemaError
)
from backend.app.services.query_history_service import (
    get_dataset_query_history,
    get_query_by_id
)
from backend.app.services.sql_validator import SQLValidationError
from backend.app.services.query_executor import QueryExecutionError
from backend.app.database.user_models import User
from backend.app.api.dependencies.dataset_access import get_owned_dataset
from backend.app.api.dependencies.auth import get_current_user

from backend.app.services.llm_providers.gemini import (
    LLMConfigurationError,
    SQLGenerationError,
    AnswerGenerationError,
)


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/datasets",
    tags=["Queries"]
)

history_router = APIRouter(tags=["Query History"])

@router.post(
    "/{dataset_id}/query",
    response_model=QueryResponse
)
def ask_dataset(
    dataset_id: int,
    request: QueryRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    dataset = get_owned_dataset(
        db=db,
        dataset_id=dataset_id,
        user_id=current_user.user_id,
    )

    try:
        return prepare_query(
            db=db,
            dataset_id=dataset_id,
            question=request.question
        )

    except DatasetNotFoundError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error)
        ) from error

    except DatasetSchemaError as error:
        raise HTTPException(
            status_code=409,
            detail=str(error)
        ) from error

    except UnanswerableQuestionError as error:
        raise HTTPException(
            status_code=422,
            detail=str(error)
        ) from error

    except SQLValidationError as error:
        raise HTTPException(
            status_code=422,
            detail=str(error)
        ) from error

    except QueryExecutionError as error:
        raise HTTPException(
            status_code=500,
            detail="The generated query could not be executed"
        ) from error

    except LLMConfigurationError as e:
        logger.exception("LLM configuration failure")
        raise HTTPException(
            status_code=503,
            detail="The AI service is not currently configured"
        ) from e

    except (SQLGenerationError, AnswerGenerationError) as e:
        logger.exception("LLM request failed")
        raise HTTPException(
            status_code=502,
            detail="The AI service could not process this question. Please try again."
        ) from e

    except QueryHistorySaveError as e:
        logger.exception("Query history persistence failed")
        raise HTTPException(
            status_code=500,
            detail="The query was proceeded, but its history could not be saved."
        ) from e

    except Exception as e:
        logger.exception(
            "Unexpexted query pipeline failure for dataset %s",
            dataset_id
        )
        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred while processing your question."
        ) from e


@history_router.get(
    "/api/v1/datasets/{dataset_id}/queries",
    response_model=QueryHistoryListResponse
)
def list_dataset_queries(
    dataset_id : int,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    dataset = get_owned_dataset(
        db=db,
        dataset_id=dataset_id,
        user_id=current_user.user_id,
    )

    queries = get_dataset_query_history(
        db=db,
        dataset_id=dataset_id,
        limit=limit,
        offset=offset
    )

    return {
        "queries": queries,
        "limit": limit,
        "offset": offset
    }


@history_router.get(
    "/api/v1/queries/{query_id}",
    response_model=QueryHistoryDetail
)
def retrieve_query(
    query_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = get_query_by_id(
        db=db,
        query_id=query_id
    )

    if query is None:
        raise HTTPException(
            status_code=404,
            detail="Query history record not found"
        )

    get_owned_dataset(
        db=db,
        dataset_id=query.dataset_id,
        user_id=current_user.user_id
    )

    return query