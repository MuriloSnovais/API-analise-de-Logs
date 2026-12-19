from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

SUSPECT_LOGS = [{"ip": "177.127.122.97", "login": "failed"} for _ in range(6)]


def _counter(name: str) -> float:
    """Lê o valor atual de um contador na saída de /metrics."""
    for line in client.get("/metrics").text.splitlines():
        if line.startswith(f"{name} "):
            return float(line.split()[1])
    return 0.0


def test_health_returns_ok():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_metrics_uses_prometheus_text_format():
    client.get("/")
    response = client.get("/metrics")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/plain")
    assert "http_requests_total" in response.text
    assert "http_request_duration_seconds_bucket" in response.text


def test_http_metrics_use_route_template_and_status():
    client.get("/")
    text = client.get("/metrics").text
    assert 'handler="/"' in text
    assert 'status="200"' in text


def test_health_and_metrics_are_not_counted():
    client.get("/health")
    client.get("/metrics")
    text = client.get("/metrics").text
    assert 'handler="/health"' not in text
    assert 'handler="/metrics"' not in text


def test_unknown_paths_share_one_label():
    client.get("/rota-que-nao-existe-123")
    text = client.get("/metrics").text
    assert 'handler="unmatched"' in text
    assert "rota-que-nao-existe-123" not in text


def test_validation_errors_are_counted_as_422():
    client.post("/analise", json=[{"ip": "nao-e-ip", "login": "failed"}])
    assert 'status="422"' in client.get("/metrics").text


def test_domain_metrics_follow_the_analysis():
    logs_before = _counter("logs_ingested_total")
    anomalies_before = _counter("anomalies_detected_total")

    response = client.post("/analise", json=SUSPECT_LOGS)

    assert response.status_code == 200
    assert _counter("logs_ingested_total") - logs_before == 6
    assert _counter("anomalies_detected_total") - anomalies_before == 1