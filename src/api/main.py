"""
FastAPI application entry point.
"""

from fastapi import FastAPI

from src.api.routers import peers, tasks

app = FastAPI(
    title="AmneziaWG API",
    description="WireGuard peer management for Amnezia",
    version="0.1.0",
)

app.include_router(peers.router)
app.include_router(tasks.router)


@app.get("/health")
async def health() -> dict:
    return {"status": "ok"}
