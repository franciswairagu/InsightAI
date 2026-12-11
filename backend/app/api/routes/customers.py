from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.app.database.dependancies import get_db
from backend.app.schemas.customer import CustomerResponse
from backend.app.services.customer_service import get_all_customers


router = APIRouter()

@router.get(
    "/customers",
    response_model=list[CustomerResponse]
)
def list_customers(
    location:str | None = None,
    db:Session = Depends(get_db)
):
    return get_all_customers(db, location)
