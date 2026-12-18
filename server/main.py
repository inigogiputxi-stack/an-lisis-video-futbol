"""Servidor API de PitchReplay."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from database import initialize_database
from projects import router as projects_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Prepara los recursos al iniciar el servidor."""
    initialize_database()
    yield

app = FastAPI(
    title="PitchReplay API",
    description="Servidor de proyectos y análisis de fútbol.",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://inigogiputxi-stack.github.io"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

app.include_router(projects_router)

@app.get("/")
def home():
    return {
        "application": "PitchReplay",
        "status": "online",
        "version": "0.1.0",
    }

@app.get("/api/v1/health")
def health():
    return {
        "status": "ok",
        "service": "pitchreplay-api",
        "database": "initialized",
    }
