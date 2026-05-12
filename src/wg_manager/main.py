"""
Точка входа wg-manager микросервиса.

Запуск: uvicorn src.wg_manager.main:app --host 0.0.0.0 --port 8001
"""

from fastapi import FastAPI

from src.wg_manager.routers import internal

app = FastAPI(
    title="WG Manager (internal)",
    description="Internal API for WireGuard management. Not exposed publicly.",
    version="0.1.0",
    docs_url=None,      # Swagger отключён — только internal use
    redoc_url=None,
)

app.include_router(internal.router)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}
