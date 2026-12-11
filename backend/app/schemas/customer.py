from datetime import datetime 
from pydantic import (
    BaseModel, ConfigDict,
    EmailStr, Field
)

class CustomerResponse(BaseModel):
    customer_id: int
    name:  str
    email: str
    location: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class CustomerCreate(BaseModel):
    name:str = Field(min_length=2, max_length=100)
    email: EmailStr
    location:str | None = Field(default=None, max_length=100)


class CustomerUpdate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    location: str | None = Field(default=None, max_length=100)