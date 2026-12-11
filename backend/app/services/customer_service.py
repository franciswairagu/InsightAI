from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.database.models import Customer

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
