from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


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


class DatasetColumnProfile(BaseModel):
    column_name: str
    database_column_name: str
    data_type: str
    column_type: str
    missing_count: int
    missing_percentage: float
    distinct_count: int
    statistics: dict[str, Any] | None
    top_values: list[dict[str, Any]]
    histogram: list[dict[str, Any]] = Field(default_factory=list)


class DatasetProfileOverview(BaseModel):
    row_count: int
    column_count: int
    duplicate_rows: int


class DatasetProfileQuality(BaseModel):
    missing_values: int
    completeness_percentage: float


class DatasetCorrelation(BaseModel):
    column_1: str
    column_2: str
    correlation: float
    sample_size: int


class DatasetCorrelationMatrix(BaseModel):
    columns: list[str]
    values: list[list[float | None]]

class DatasetProfileResponse(BaseModel):
    dataset_id: int
    filename: str
    overview: DatasetProfileOverview
    data_quality: DatasetProfileQuality
    columns: list[DatasetColumnProfile]
    insights: list[dict[str, Any]] = Field(default_factory=list)
    correlations: list[DatasetCorrelation] = Field(default_factory=list)
    correlation_matrix: DatasetCorrelationMatrix | None = None