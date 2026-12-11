from sqlalchemy import create_engine, text
from backend.app.core.config import settings

if not settings.DATABASE_URL:
    raise RuntimeError("DATABASE_URL is not configured")

engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True
)

def test_database_connection():
    with engine.connect() as connection:
        result = connection.execute(text("SELECT 1"))
        return result.scalar()