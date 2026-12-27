from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.database.dataset_models import Dataset


def get_owned_dataset(
        db: Session,
        dataset_id: int,
        user_id: int,
) -> Dataset:

    statement = select(Dataset).where(
        Dataset.dataset_id == dataset_id,
        Dataset.user_id == user_id
    )

    dataset = db.scalar(statement)

    if dataset is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Dataset not found."
        )

    return dataset