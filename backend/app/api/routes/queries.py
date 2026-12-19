from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.app.database.dependancies import get_db
from backend.app.schemas.query import QueryRequest, QueryResponse
from backend.app.services.query_engine import (
    prepare_query,
    UnanswerableQuestionError
)
from backend.app.services.query_service import (
    DatasetNotFoundError,
    DatasetSchemaError
)
from backend.app.services.sql_validator import SQLValidationError
from backend.app.services.query_executor import QueryExecutionError


router = APIRouter(
    prefix="/datasets",
    tags=["Queries"]
)

@router.post(
    "/{dataset_id}/query",
    response_model=QueryResponse
)
def ask_dataset(
    dataset_id: int,
    request: QueryRequest,
    db: Session = Depends(get_db)
):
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