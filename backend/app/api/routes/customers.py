from fastapi import (
    APIRouter, Depends,
    HTTPException, status
)
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from backend.app.database.dependancies import get_db
from backend.app.schemas.customer import (
    CustomerResponse, CustomerCreate,
    CustomerUpdate
)
from backend.app.services.customer_service import (
    get_all_customers, create_customer, 
    update_customer, delete_customer
)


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


@router.post(
    "/customers",
    response_model=CustomerResponse,
    status_code=status.HTTP_201_CREATED
)
def add_customer(
    customer_data: CustomerCreate,
    db: Session = Depends(get_db)
):
    try:
        return create_customer(db, customer_data)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A customer with this email already exists"
        )


@router.put(
    "/customers/{customer_id}",
    response_model=CustomerResponse
)
def edit_customer(
    customer_id: int,
    customer_data: CustomerUpdate,
    db: Session = Depends(get_db)
):
    try:
        customer =  update_customer(
            db, 
            customer_id, 
            customer_data
        )

        if customer is None:
            raise HTTPException(
                status_code=404,
                detail="Customer not found"
            )

        return customer

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="A customer with this email already exists."
        )

@router.delete(
    "/customers/{customer_id}",
    status_code=status.HTTP_204_NO_CONTENT
)
def remove_customer(
    customer_id: int,
    db: Session = Depends(get_db)
):
    try:
        deleted = delete_customer(db, customer_id)
   
    except IntegrityError:
        db.rollback()
        raise  HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot delete a customer who has existing orders."
        )
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Customer not found."
        )

    return None