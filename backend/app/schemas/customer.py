from datetime import datetime 
from pydantic import BaseModel, ConfigDict

class CustomerResponse(BaseModel):
    customer_id: int
    name:  str
    email: str
    location: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
    