from sqlalchemy import select

from backend.app.database.session import SessionLocal
from backend.app.database.models import Customer, Product

def test_database_records():
    db = SessionLocal()

    try:
        customers = db.scalars(
            select(Customer)
        ).all()

        nairobi_customers = db.scalars(
            select(Customer).where(
                Customer.location == "Nairobi"
            )
        ).all()

        products = db.scalars(
            select(Product)
        ).all()

        print("\nCUSTOMERS")

        for customer in customers:
            print(
                customer.name,
                customer.email,
                customer.location
            )

        print("\nPRODUCTS")

        for product in products:
            print(
                product.product_name,
                product.unit_price
            )

        print("\nCUSTOMERS FROM NAIROBI")

        for customer in nairobi_customers:
            print(
                customer.name,
                customer.email,
                customer.location
            )

    finally:
        db.close()


if __name__ == "__main__":
    test_database_records()