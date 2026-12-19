
import asyncio
import os
import random

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

PROTECTED_PATHS = {"/health", "/metrics"}


def _number(name: str) -> float:
    try:
        return float(os.getenv(name, "0"))
    except ValueError:
        return 0.0


async def _inject_faults(request: Request, call_next):
    if request.url.path in PROTECTED_PATHS:
        return await call_next(request)

    latency_ms = _number("FAULT_LATENCY_MS")
    if latency_ms > 0:
        await asyncio.sleep(latency_ms / 1000)

    if random.random() * 100 < _number("FAULT_ERROR_PERCENT"):
        return JSONResponse({"detail": "falha simulada"}, status_code=500)

    return await call_next(request)


def setup_fault_injection(app: FastAPI) -> None:
    app.middleware("http")(_inject_faults)
