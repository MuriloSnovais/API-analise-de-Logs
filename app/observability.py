"""Observabilidade da API: métricas de tráfego HTTP e métricas de domínio.

As métricas ficam no registro padrão do prometheus_client e são lidas pelo
Prometheus em GET /metrics.
"""

import time

from fastapi import FastAPI, Request, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from starlette.routing import Match

# Rotas operacionais não entram nas métricas de tráfego (senão poluem RPS e latência).
IGNORED_PATHS = {"/metrics", "/health"}

HTTP_REQUESTS = Counter(
    "http_requests",
    "Total de requisições HTTP",
    ["method", "handler", "status"],
)
HTTP_LATENCY = Histogram(
    "http_request_duration_seconds",
    "Duração das requisições HTTP em segundos",
    ["handler"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10),
)

# Métricas de domínio: o que a API faz, não só como ela responde.
LOGS_INGESTED = Counter(
    "logs_ingested",
    "Total de eventos de login recebidos para análise",
)
ANOMALIES_DETECTED = Counter(
    "anomalies_detected",
    "Total de IPs classificados como suspeitos pelo motor de análise",
)


def _route_template(request: Request) -> str:
    """Devolve o padrão da rota (ex.: /analise) e não o caminho real da requisição.

    Caminhos desconhecidos viram "unmatched", para um scanner batendo em mil URLs
    diferentes não criar mil séries de métricas (explosão de cardinalidade).
    """
    for route in request.app.routes:
        match, _ = route.matches(request.scope)
        if match == Match.FULL:
            return route.path
    return "unmatched"


async def _record_http_metrics(request: Request, call_next):
    if request.url.path in IGNORED_PATHS:
        return await call_next(request)

    start = time.perf_counter()
    status = 500  # se a rota levantar exceção, a requisição é contada como 500
    try:
        response = await call_next(request)
        status = response.status_code
        return response
    finally:
        handler = _route_template(request)
        HTTP_REQUESTS.labels(request.method, handler, str(status)).inc()
        HTTP_LATENCY.labels(handler).observe(time.perf_counter() - start)


def setup_observability(app: FastAPI) -> None:
    """Liga o middleware de métricas e expõe GET /metrics."""
    app.middleware("http")(_record_http_metrics)

    @app.get("/metrics", include_in_schema=False)
    def metrics() -> Response:
        return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)