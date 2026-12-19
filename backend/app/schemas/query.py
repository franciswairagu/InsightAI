from typing import Any, Literal
from pydantic import BaseModel, Field


class QueryRequest(BaseModel):
    question: str = Field(
        min_length=3,
        max_length=1000,
        description="Natural-language question about the selected dataset."
    )


class QueryResults(BaseModel):
    columns: list[str]
    rows: list[dict[str, Any]]
    row_count: int


class VisualizationResponse(BaseModel):
    chart_type: Literal["bar", "line", "pie"] | None = None
    x_column: str | None = None
    y_column: str | None = None
    reason: str


class QueryResponse(BaseModel):
    dataset_id: int
    question: str
    sql: str
    explanation: str
    answer: str
    results: QueryResults
    visualization: VisualizationResponse