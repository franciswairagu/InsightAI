import logging
import os
import sys

from fastapi import FastAPI

from backend.app.core.config import settings
from backend.app.api.routes import (
    home, health, about, customers,
    datasets, auth, admin
)
from backend.app.api.routes.queries import (
    router as queries_router,
    history_router
)

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO").upper(),
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
    stream=sys.stdout,
)

app = FastAPI(
    title=settings.APP_NAME,
    description=settings.APP_DESCRIPTION,
    version=settings.APP_VERSION
)

app.include_router(
    home.router,
    prefix=settings.APP_PREFIX,
    tags=["Home"]
)

app.include_router(
    health.router,
    prefix=settings.APP_PREFIX,
    tags=["Health"]
)

app.include_router(
    about.router,
    prefix=settings.APP_PREFIX,
    tags=["About"]
)

app.include_router(
    customers.router,
    prefix=settings.APP_PREFIX,
    tags=["Customers"]
)

app.include_router(
    datasets.router,
    prefix=f"{settings.APP_PREFIX}/datasets",
    tags=["Datasets"]
)

app.include_router(
    queries_router,
    prefix=settings.APP_PREFIX
)

app.include_router(history_router)

app.include_router(
    auth.router,
    prefix=settings.APP_PREFIX,
)

app.include_router(
    admin.router,
    prefix=f"{settings.APP_PREFIX}/admin",
    tags=["Admin",]
)