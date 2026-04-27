"""FastAPI entry point for FaceCheck."""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import __version__
from app.api.routes import router
from app.config import settings
from app.db.database import init_db

logging.basicConfig(level=settings.log_level)
logger = logging.getLogger("facecheck")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Run on startup/shutdown."""
    logger.info("FaceCheck starting up (model=%s)", settings.claude_model)
    init_db()
    yield
    logger.info("FaceCheck shutting down")


app = FastAPI(
    title="FaceCheck API",
    description=(
        "AI-powered daily facial biomarker health alert system. "
        "CSC 675 Capstone in AI · DePaul University."
    ),
    version=__version__,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.get("/", tags=["meta"])
def root() -> dict:
    return {
        "name": "FaceCheck API",
        "version": __version__,
        "docs": "/docs",
    }
