from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class AdminStatsResponse(BaseModel):
    total_users: int
    admin_users: int
    total_datasets: int
    stored_datasets: int
    total_records: int
    total_queries: int


class AdminUserSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: int
    email: str
    full_name: str | None = None
    profile_picture: str | None = None
    role: str
    created_at: datetime


class AdminUserListResponse(BaseModel):
    users: list[AdminUserSummary]
    total: int
    limit: int
    offset: int


class UserRoleUpdate(BaseModel):
    role: str = Field(pattern="^(user|admin)$")


class AdminDatasetSummary(BaseModel):
    dataset_id: int
    user_id: int | None
    owner_email: str | None
    original_filename: str
    table_name: str
    row_count: int
    column_count: int
    status: str
    created_at: datetime


class AdminDatasetListResponse(BaseModel):
    datasets: list[AdminDatasetSummary]
    total: int
    limit: int
    offset: int