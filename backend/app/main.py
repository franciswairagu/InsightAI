from fastapi import FastAPI

from backend.app.core.config import Settings
from backend.app.api.routes import home, health

app = FastAPI(
    title=Settings.APP_NAME,
    description=Settings.APP_DESCRIPTION,
    version=Settings.APP_VERSION
)

app.include_router(
    home.router,
    prefix=Settings.APP_PREFiX,
    tags=["Home"]
)

app.include_router(
    health.router,
    prefix=Settings.APP_PREFIX,
    tags=["Health"]
)