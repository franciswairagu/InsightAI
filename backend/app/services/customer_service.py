from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.database.models import Customer
from backend.app.schemas.customer import CustomerCreate, CustomerUpdate

def get_all_customers(
        db:Session,
        location:str | None = None
) -> list[Customer]:
    query = select(Customer)

    if location:
        query = query.where(
            Customer.location == location
        )
    customers = db.scalars(query).all()

    return list(customers)


def create_customer(
        db: Session,
        customer_data: CustomerCreate
) -> Customer:
    new_customer = Customer(
        name=customer_data.name,
        email=customer_data.email,
        location=customer_data.location
    )

    try:
        db.add(new_customer)
        db.commit()
        db.refresh(new_customer)
    except Exception:
        db.rollback()
        raise

    return new_customer


def update_customer(
        db: Session,
        customer_id: int,
        customer_data: CustomerUpdate
) -> Customer | None:
    customer = db.get(Customer, customer_id)

    if customer is None:
        return None

    customer.name = customer_data.name
    customer.email = customer_data.email
    customer.location = customer_data.location

    try:
        db.commit()
        db.refresh(customer)
    except Exception:
        db.rollback()
        raise

    return customer


def delete_customer(
        db: Session,
        customer_id: int
) -> bool:

    customer = db.get(Customer, customer_id)

    if customer is None:
        return False

    try:
        db.delete(customer)
        db.commit()

    except Exception:
        db.rollback()
        raise

    return True