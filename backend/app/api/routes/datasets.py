from fastapi import (
    APIRouter, UploadFile, File, 
    HTTPException, Depends
)
from sqlalchemy.orm import Session
from backend.app.database.dependancies import get_db
from backend.app.services.dataset_service import (
    inspect_csv,
    register_dataset,
    CSVValidationError
)

router = APIRouter()

MAX_FILE_SIZE = 5 * 1024 * 1024 # 5MB

@router.post("/upload")
async def upload_dataset(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    if not file.filename.lower().endswith(".csv"):
        raise HTTPException(
            status_code=400,
            detail="Only CSV files are allowed."
        )

    file_content = await file.read(MAX_FILE_SIZE + 1)

    if len(file_content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="File exceeds the 5 MB upload limit."
        )

    try:
        # Step 1: Inspect the csv 
        report = inspect_csv(file_content)

        # Step 2: Register dataset and column metadata 
        dataset = register_dataset(
            db=db,
            filename=file.filename,
            report=report
        )

    except CSVValidationError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    finally:
        await file.close()

    return {
        "message": "CSV uploaded and registered successfully.",
        "dataset": {
            "dataset_id": dataset.dataset_id,
            "filename": dataset.original_filename,
            "row_count": dataset.row_count,
            "column_count": dataset.column_count,
            "status": dataset.status,
            "created_at": dataset.created_at
        }
    }
