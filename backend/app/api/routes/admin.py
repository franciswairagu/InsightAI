import logging

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from backend.app.api.dependencies.admin import require_admin
from backend.app.database.dependancies import get_db
from backend.app.database.user_models import User
from backend.app.database.dataset_models import Dataset
from backend.app.database.query_models import QueryHistory

from backend.app.schemas.admin import (
    AdminStatsResponse,
    AdminUserSummary,
    AdminUserListResponse,
    UserRoleUpdate,
    AdminDatasetSummary,
    AdminDatasetListResponse,
)

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/stats", response_model=AdminStatsResponse)
def get_admin_stats(
    db: Session = Depends(get_db),
    _: User = Depends(require_admin)
):
    total_users = db.scalar(
        select(func.count()).select_from(User)
    ) or 0

    admin_users = db.scalar(
        select(func.count())
        .select_from(User)
        .where(User.role == "admin")
    ) or 0

    stored_datasets = db.scalar(
        select(func.count())
        .select_from(Dataset)
        .where(Dataset.status == "stored")
    ) or 0

    total_datasets = db.scalar(
        select(func.count()).select_from(Dataset)
    ) or 0

    total_records = db.scalar(
        select(func.coalesce(func.sum(Dataset.row_count), 0))
        .select_from(Dataset)
    ) or 0

    total_queries = db.scalar(
        select(func.count()).select_from(QueryHistory)
    ) or 0

    return AdminStatsResponse(
        total_users=total_users,
        admin_users=admin_users,
        total_datasets=total_datasets,
        stored_datasets=stored_datasets,
        total_records=total_records,
        total_queries=total_queries,
    )


@router.get("/users", response_model=AdminUserListResponse)
def list_all_users(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    search: str | None = Query(default=None, max_length=255),
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    statement = select(User)

    if search and search.strip():
        term = f"%{search.strip()}%"
        statement = statement.where(
            or_(
                User.email.ilike(term),
                User.full_name.ilike(term),
            )
        )

    total = db.scalar(
        select(func.count()).select_from(statement.subquery())
    ) or 0

    users = db.scalars(
        statement
        .order_by(User.created_at.desc())
        .limit(limit)
        .offset(offset)
    ).all()

    return AdminUserListResponse(
        users=users,
        total=total,
        limit=limit,
        offset=offset,
    )


@router.patch(
    "/users/{user_id}/role",
    response_model=AdminUserSummary,
)
def update_user_role(
    user_id: int,
    payload: UserRoleUpdate,
    db: Session = Depends(get_db),
    current_admin: User = Depends(require_admin)
):
    target_user = db.scalar(
        select(User).where(User.user_id == user_id)
    )

    if target_user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found.",
        )

    if(
        target_user.user_id == current_admin.user_id
        and payload.role != "admin"
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot remove your own administrator privileges.",
        )

    target_user.role = payload.role

    try:
        db.commit()
        db.refresh(target_user)
    except Exception:
        db.rollback()
        logger.exception("Failed to update role for user_id=%s", user_id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to update user role."
        )

    return target_user


@router.get("/datasets", response_model=AdminDatasetListResponse)
def list_all_datasets(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    _: User = Depends(require_admin)
):
    total = db.scalar(
        select(func.count()).select_from(Dataset)
    ) or 0

    statement = (
        select(Dataset, User.email)
        .outerjoin(User, Dataset.user_id == User.user_id)
        .order_by(Dataset.created_at.desc())
        .limit(limit)
        .offset(offset)
    )

    rows = db.execute(statement).all()

    datasets = [
        AdminDatasetSummary(
            dataset_id=dataset.dataset_id,
            user_id=dataset.user_id,
            owner_email=owner_email,
            original_filename=dataset.original_filename,
            table_name=dataset.table_name,
            row_count=dataset.row_count,
            column_count=dataset.column_count,
            status=dataset.status,
            created_at=dataset.creates_at,
        )
        for dataset, owner_email in rows
    ]

    return AdminDatasetListResponse(
        datasets=datasets,
        total=total,
        limit=limit,
        offset=offset
    )