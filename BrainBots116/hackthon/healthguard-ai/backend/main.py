"""
HealthGuard AI — FastAPI Backend
Main application entry point
"""
import sys
import os
from pathlib import Path

# Add backend directory to path
sys.path.insert(0, os.path.dirname(__file__))

# Load .env from backend/ directory before any other imports
try:
    from dotenv import load_dotenv
    _env_file = Path(__file__).parent / ".env"
    if _env_file.exists():
        load_dotenv(dotenv_path=_env_file, override=False)
except ImportError:
    pass  # python-dotenv optional — key can also be set as OS env var

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager

from database.db import init_db, seed_db
from api.routes import router
from services.openai_service import get_ai_mode, get_openai_model


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    init_db()
    seed_db()
    mode = get_ai_mode()
    model_info = f" ({get_openai_model()})" if mode == "openai" else ""
    print(f"✅ HealthGuard AI backend started — AI mode: {mode.upper()}{model_info}")
    print("   Database initialized with demo data")
    yield
    # Shutdown
    print("HealthGuard AI backend stopped")


app = FastAPI(
    title="HealthGuard AI API",
    description="AI-powered health monitoring and analysis platform",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api")


@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "service": "HealthGuard AI",
        "version": "1.0.0",
    }


@app.get("/")
async def root():
    return {
        "message": "HealthGuard AI — From Health Data to Intelligent Action",
        "docs": "/docs",
        "health": "/health",
    }
