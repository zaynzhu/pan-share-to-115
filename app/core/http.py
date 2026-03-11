from __future__ import annotations

import httpx

from .settings import Settings


def build_client(settings: Settings) -> httpx.Client:
    headers = {
        "User-Agent": settings.user_agent,
        "Accept": "application/json, text/plain, */*",
    }
    return httpx.Client(headers=headers, timeout=settings.download_timeout)
