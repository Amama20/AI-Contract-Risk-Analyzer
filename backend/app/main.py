"""
AI-Powered Contract & Legal Document Risk Analyzer — FastAPI application entrypoint.

Modular architecture:
    routers/    -> HTTP layer (thin controllers)
    services/   -> business logic / AI pipeline (document processing, NLP, LLM,
                   risk detection, summarization, vector search, report generation)
    models.py   -> ORM models
    schemas.py  -> Pydantic I/O contracts
    security.py -> auth (JWT + RBAC)
"""
import logging

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.database import init_db
from app.routers import auth, documents, analysis, search, dashboard, reports, admin

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("app")

app = FastAPI(
    title=settings.APP_NAME,
    description="Production-ready AI system for contract analysis, risk detection, "
                 "summarization, semantic search, and report generation.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------- #
# Centralized error handling
# ---------------------------------------------------------------------- #
@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "An unexpected error occurred. Please try again or contact support."},
    )


@app.on_event("startup")
def on_startup():
    init_db()
    logger.info("Database initialized. LLM provider order: %s", settings.LLM_PROVIDER)


@app.get("/", tags=["Health"])
def root():
    return {"status": "ok", "app": settings.APP_NAME}


@app.get("/api/health", tags=["Health"])
def health():
    return {"status": "healthy"}


app.include_router(auth.router)
app.include_router(documents.router)
app.include_router(analysis.router)
app.include_router(search.router)
app.include_router(dashboard.router)
app.include_router(reports.router)
app.include_router(admin.router)
