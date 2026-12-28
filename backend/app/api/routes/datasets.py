import time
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
from backend.app.database.user_models import User
from backend.app.api.dependencies.auth import get_current_user
from backend.app.api.dependencies.dataset_access import get_owned_dataset

import logging

logger = logging.getLogger(__name__)

router = APIRouter()

MAX_FILE_SIZE = 20 * 1024 * 1024 # 20MB

@router.post("/upload", status_code=201)
async def upload_dataset(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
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
        logger.info(
            "UPLOAD START filename=%s user_id=%s",
            filename,
            current_user.user_id,
        )

        # Read uploaded file
        started = time.perf_counter()
        file_content = await file.read(MAX_FILE_SIZE + 1)

        if len(file_content) > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=413,
                detail="File exceeds the 20 MB upload limit."
            )

        logger.info(
            "UPLOAD FILE RECEIVED filename=%s size_mb=%.2f duration=%.2fs",
            filename,
            len(file_content) / (1024 * 1024),
            time.perf_counter() - started,
        )

        stage_started = time.perf_counter()

        df = load_dataset(file_content, filename)

        logger.info(
            "Upload filename=%s stage=file_parsing duration=%.2fs rows=%s columns=%s",
            filename,
            time.perf_counter() - stage_started,
            len(df),
            len(df.columns),
        )

        stage_started = time.perf_counter()

        report = inspect_dataframe(df)

        logger.info(
            "Upload filename=%s stage=data_inspection duration=%.2fs",
            filename,
            time.perf_counter() - stage_started,
        )

        # Store metadata, table and records
        dataset = store_dataset(
            db=db,
            filename=filename,
            df=df,
            report=report,
            user_id=current_user.user_id
        )

        logger.info(
            "UPLOAD COMPLETE filename=%s dataset_id=%s total_duration=%.2fs",
            filename,
            dataset.dataset_id,
            time.perf_counter() - started,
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

    except HTTPException:
        raise

    except Exception:
        db.rollback()
        logger.exception(
            "Unexpected dataset upload failure for filename=%s",
            filename,
        )
        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred while uploading the dataset."
        )

    finally:
        await file.close()


@router.get("", response_model=DatasetListResponse)
def list_datasets(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    total_statement = (
        select(func.count())
        .select_from(Dataset)
        .where(Dataset.user_id == current_user.user_id)
    )

    total = db.scalar(total_statement)

    statement = (
        select(Dataset)
        .where(Dataset.user_id == current_user.user_id)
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
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        dataset = get_owned_dataset(
            db=db,
            dataset_id=dataset_id,
            user_id=current_user.user_id
        )

        return delete_dataset(
            db=db,
            dataset_id=dataset.dataset_id
        )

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
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return get_owned_dataset(
        db=db,
        dataset_id=dataset_id,
        user_id=current_user.user_id
    )


@router.get(
    "/{dataset_id}/schema",
    response_model=DatasetSchemaResponse
)
def retrieve_dataset_schema(
    dataset_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    dataset = get_owned_dataset(
        db=db,
        dataset_id=dataset_id,
        user_id=current_user.user_id
    )

    try:
        return get_dataset_schema(
            db=db,
            dataset_id=dataset.dataset_id,
        )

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
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    dataset = get_owned_dataset(
        db=db,
        dataset_id=dataset_id,
        user_id=current_user.user_id
    )

    try:
        return profile_dataset(
            db=db,
            dataset_id=dataset.dataset_id
        )

    except DatasetProfileError as e:
        raise HTTPException(
            status_code=409,
            detail=str(e)
        ) from e