from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.app.core.config import settings
from backend.app.core.logging import setup_logging, logger
from backend.app.api.endpoints import router as api_router
from backend.app.core.metadata import ENTERPRISE_METADATA
from backend.app.services.schema_retriever import schema_retriever

setup_logging()

app = FastAPI(
    title=settings.PROJECT_NAME,
    version="1.0.0",
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    docs_url=f"{settings.API_V1_STR}/docs",
    redoc_url=f"{settings.API_V1_STR}/redoc"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix=settings.API_V1_STR)

@app.on_event("startup")
def startup_event():
    logger.info("Starting up API Server...")
    try:
        schema_retriever.register_schema_metadata(ENTERPRISE_METADATA)
        logger.info("Loaded metadata vectors.")
    except Exception as e:
        logger.critical(f"Startup vector loading failed: {e}")

@app.on_event("shutdown")
def shutdown_event():
    logger.info("Shutting down API Server...")
