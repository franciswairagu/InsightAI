from fastapi import (
    APIRouter, UploadFile, File, 
    HTTPException, Depends
)
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError

from backend.app.database.dependancies import get_db
from backend.app.services.dataset_service import (
    CSVValidationError,
    load_csv,
    inspect_dataframe,
    store_dataset
)

router = APIRouter()

MAX_FILE_SIZE = 5 * 1024 * 1024 # 5MB

@router.post("/upload", status_code=201)
async def upload_dataset(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    filename = file.filename or ""
    if not filename.lower().endswith(".csv"):
        raise HTTPException(
            status_code=400,
            detail="Only CSV files are allowed.$28$"
        )

    try:
        # Read uploaded file 
        file_content = await file.read(MAX_FILE_SIZE + 1)

        if len(file_content) > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=413,
                detail="File exceeds the 5 MB upload limit.$08$"
            )

        # Load and inspect CSV 
        df = load_csv(file_content)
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
        raise HTTPException(
            status_code=500,
            detail="Dataset storage failed$2002$"
        )

    finally:
        await file.close()