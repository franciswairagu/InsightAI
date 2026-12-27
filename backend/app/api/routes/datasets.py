from fastapi import (
    APIRouter, UploadFile, File, 
    HTTPException, Depends, Query
)
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy import select, func

from backend.app.database.dataset_models import Dataset
from backend.app.schemas.dataset import (
    DatasetSummary,
    DatasetListResponse,
    DatasetDetail,
    DatasetSchemaResponse,
    DatasetProfileResponse
)
from backend.app.services.dataset_profiling_service import (
    profile_dataset,
    DatasetProfileNotFoundError,
    DatasetProfileError
)
from backend.app.services.query_service import (
    get_dataset_schema,
    DatasetNotFoundError,
    DatasetSchemaError
)
from backend.app.database.dependancies import get_db
from backend.app.services.dataset_service import (
    CSVValidationError,
    load_dataset,
    inspect_dataframe,
    store_dataset,
    delete_dataset
)

import logging

logger = logging.getLogger(__name__)

router = APIRouter()

MAX_FILE_SIZE = 20 * 1024 * 1024 # 20MB

@router.post("/upload", status_code=201)
async def upload_dataset(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    filename = file.filename or ""
    allowed_extensions = {".csv", ".xlsx", ".xls"}

    extension = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""

    if extension not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail="Unsupported file format. Upload CSV, XLSX, or XLS"
        )

    try:
        # Read uploaded file 
        file_content = await file.read(MAX_FILE_SIZE + 1)

        if len(file_content) > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=413,
                detail="File exceeds the 20 MB upload limit.$08$"
            )

        # Load and inspect CSV 
        df = load_dataset(file_content, filename)
        report = inspect_dataframe(df)

        # Store metadata, table and records 
        dataset = store_dataset(
            db=db,
            filename=filename,
            df=df,
            report=report
        )


        return {
            "message": "Dataset uploaded and stored successfully.",
            "dataset": {
                "dataset_id": dataset.dataset_id,
                "filename": dataset.original_filename,
                "table_name": dataset.table_name,
                "row_count": dataset.row_count,
                "column_count": dataset.column_count,
                "status": dataset.status,
                "created_at": dataset.created_at
            },
            "validation_report":report
        }

    except CSVValidationError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except SQLAlchemyError:
        db.rollback()
        logger.exception("Dataset upload failed during database operation.")
        raise HTTPException(
            status_code=500,
            detail="Dataset storage failed$2002$"
        )

    finally:
        await file.close()


@router.get("", response_model=DatasetListResponse)
def list_datasets(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db)
):
    total = db.scalar(
        select(func.count()).select_from(Dataset)
    )

    statement = (
        select(Dataset)
        .order_by(Dataset.created_at.desc())
        .limit(limit)
        .offset(offset)
    )

    datasets = db.scalars(statement).all()

    return {
        "datasets": datasets,
        "total": total or 0,
        "limit": limit,
        "offset": offset
    }



@router.delete("/{dataset_id}")
def remove_dataset(
    dataset_id: int,
    db: Session = Depends(get_db)
):
    try:
        return delete_dataset(
            db=db,
            dataset_id=dataset_id
        )

    except ValueError as e:
        raise HTTPException(
            status_code=404,
            detail=str(e)
        ) from e

    except SQLAlchemyError:
        db.rollback()
        logger.exception(
            "Dataset deletion failed for iD %s",
            dataset_id
        )

        raise HTTPException(
            status_code=500,
            detail="Dataset deletion failed."
        )


@router.get("/{dataset_id}", response_model=DatasetDetail)
def get_dataset_details(
    dataset_id: int,
    db: Session = Depends(get_db)
):
    dataset = db.get(Dataset, dataset_id)

    if dataset is None:
        raise HTTPException(
            status_code=404,
            detail="Dataset not found"
        )

    return dataset


@router.get(
    "/{dataset_id}/schema",
    response_model=DatasetSchemaResponse
)
def retrieve_dataset_schema(
    dataset_id: int,
    db: Session = Depends(get_db)
):
    try:
        return get_dataset_schema(
            db=db,
            dataset_id=dataset_id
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


@router.get(
    "/{dataset_id}/profile",
    response_model=DatasetProfileResponse
)
def retrieve_dataset_profile(
    dataset_id: int,
    db: Session = Depends(get_db)
):
    try:
        return profile_dataset(
            db=db,
            dataset_id=dataset_id
        )

    except DatasetProfileNotFoundError as e:
        raise HTTPException(
            status_code=404,
            detail=str(e)
        ) from e

    except DatasetProfileError as e:
        raise HTTPException(
            status_code=409,
            detail=str(e)
        ) from e 