"""Servidor API de PitchReplay."""

from fastapi import FastAPI

app = FastAPI(
    title="PitchReplay API",
    description="Servidor de proyectos y análisis de fútbol.",
    version="0.1.0",
)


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
    }
