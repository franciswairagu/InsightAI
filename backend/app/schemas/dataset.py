from datetime import datetime

from pydantic import BaseModel, ConfigDict


class DatasetSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    dataset_id: int
    original_filename: str
    table_name: str
    row_count: int
    column_count: int
    status: str
    created_at: datetime


class DatasetListResponse(BaseModel):
    datasets: list[DatasetSummary]
    total: int
    limit: int
    offset: int


class DatasetDetail(DatasetSummary):
    pass 

class DatasetColumnResponse(BaseModel):
    original_name: str
    database_name: str
    data_type: str
    nullable: bool
    ordinal_position: int


class DatasetSchemaResponse(BaseModel):
    dataset_id: int
    filename: str
    table_name: str
    schema: str
    columns: list[DatasetColumnResponse]
