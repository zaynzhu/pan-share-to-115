from __future__ import annotations

import logging

from fastapi import FastAPI, HTTPException, Header
from typing import Optional

from .core.settings import Settings
from .models import TransferRequest, TransferResponse
from .services.transfer import run_transfer


logging.basicConfig(level=logging.INFO)

app = FastAPI(title="Pan Share to 115", version="0.2.0")


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/transfer", response_model=TransferResponse)
def transfer(
    req: TransferRequest,
    x_api_key: Optional[str] = Header(None, alias="X-API-Key"),
) -> TransferResponse:
    settings = Settings()
    if settings.api_key and x_api_key != settings.api_key:
        raise HTTPException(status_code=401, detail="Invalid or missing API key")
    if not settings.p115_cookie and not req.dry_run:
        raise HTTPException(status_code=400, detail="P115_COOKIE is required")
    try:
        return run_transfer(req, settings)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
