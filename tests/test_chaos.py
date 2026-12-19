import time

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_faults_are_off_by_default():
    assert client.get("/").status_code == 200


def test_error_injection_returns_500_but_spares_health(monkeypatch):
    monkeypatch.setenv("FAULT_ERROR_PERCENT", "100")
    assert client.get("/").status_code == 500
    assert client.get("/health").status_code == 200


def test_injected_error_is_counted_as_5xx(monkeypatch):
    monkeypatch.setenv("FAULT_ERROR_PERCENT", "100")
    client.post("/analise", json=[])
    assert 'status="500"' in client.get("/metrics").text


def test_latency_injection_delays_and_is_measured(monkeypatch):
    monkeypatch.setenv("FAULT_LATENCY_MS", "200")
    start = time.perf_counter()
    assert client.get("/").status_code == 200
    assert time.perf_counter() - start >= 0.18


def test_invalid_fault_value_is_ignored(monkeypatch):
    monkeypatch.setenv("FAULT_ERROR_PERCENT", "abc")
    assert client.get("/").status_code == 200
