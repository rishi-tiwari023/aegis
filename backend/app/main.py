import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger
from slowapi.errors import RateLimitExceeded

from app.core.auth_middleware import AuthenticationMiddleware
from app.api.main import api_router
from app.api.routes.websocket import broadcast_live_stream_task
from app.api.routes.websocket import router as ws_router
from app.core.auth_middleware import AuthenticationMiddleware
from app.core.config import settings
from app.core.errors import (
    generic_exception_handler,
    rate_limit_exceeded_handler,
    validation_exception_handler,
)
from app.core.limiter import limiter
from app.core.logging import setup_logging
from app.core.middleware import RequestLoggingMiddleware
from app.db.mongodb import close_mongo_connection, connect_to_mongo


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    setup_logging()
    logger.info("Starting up FastAPI application...")
    await connect_to_mongo()

    # Start live telemetry broadcast task
    broadcast_task = asyncio.create_task(broadcast_live_stream_task())

    # Run model loading in a separate thread to not block event loop
    from app.services.model_service import model_service

    success = await asyncio.to_thread(
        model_service.load_model, settings.MODEL_DEFAULT_VERSION
    )
    if not success:
        logger.error("Failed to load ML model during startup.")

    yield
    # Shutdown
    logger.info("Shutting down FastAPI application...")
    broadcast_task.cancel()
    try:
        await broadcast_task
    except asyncio.CancelledError:
        pass
    await close_mongo_connection()


app = FastAPI(
    title=settings.PROJECT_NAME,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    lifespan=lifespan,
)

app.state.limiter = limiter

app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(RateLimitExceeded, rate_limit_exceeded_handler)
app.add_exception_handler(Exception, generic_exception_handler)
app.add_middleware(AuthenticationMiddleware)
app.add_middleware(RequestLoggingMiddleware)

if settings.BACKEND_CORS_ORIGINS:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            str(origin) for origin in settings.BACKEND_CORS_ORIGINS
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

app.include_router(api_router, prefix=settings.API_V1_STR)
app.include_router(ws_router)


@app.get("/")
def root():
    return {"message": "Welcome to Aegis API"}
