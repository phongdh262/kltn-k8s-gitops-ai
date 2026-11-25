from __future__ import annotations

from datetime import UTC, datetime
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from app import main as webapp


@pytest.fixture(autouse=True)
def reset_counters():
    webapp.TOTAL_HTTP_REQUESTS = 0
    webapp.TOTAL_DB_ERRORS = 0
    webapp.LAST_DB_LATENCY_MS = 0.0
    webapp._SCHEMA_READY = True
    yield


def _mock_psycopg_conn(fetchone_result):
    cursor = MagicMock()
    cursor.fetchone.return_value = fetchone_result
    conn = MagicMock()
    conn.execute.return_value = cursor
    ctx = MagicMock()
    ctx.__enter__.return_value = conn
    ctx.__exit__.return_value = False
    return ctx, conn


def test_connect_kwargs_requires_password(monkeypatch):
    monkeypatch.delenv("DB_PASSWORD", raising=False)
    with pytest.raises(RuntimeError, match="DB_PASSWORD is not configured"):
        webapp.get_connect_kwargs()


def test_connect_kwargs_preserves_special_characters(monkeypatch):
    monkeypatch.setenv("DB_HOST", "10.10.0.1")
    monkeypatch.setenv("DB_PORT", "5432")
    monkeypatch.setenv("DB_NAME", "appdb")
    monkeypatch.setenv("DB_USER", "appuser")
    monkeypatch.setenv("DB_PASSWORD", "p@ss 'word' \\ 123!")
    kwargs = webapp.get_connect_kwargs()
    assert kwargs["host"] == "10.10.0.1"
    assert kwargs["port"] == 5432
    assert kwargs["dbname"] == "appdb"
    assert kwargs["password"] == "p@ss 'word' \\ 123!"
    assert kwargs["autocommit"] is True


def test_healthz_reports_db_configured_false(monkeypatch):
    monkeypatch.delenv("DB_PASSWORD", raising=False)
    monkeypatch.setenv("NODE_NAME", "k3s-worker-01")
    client = TestClient(webapp.app)
    resp = client.get("/healthz")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["node"] == "k3s-worker-01"
    assert body["db_configured"] is False


def test_healthz_reports_db_configured_true(monkeypatch):
    monkeypatch.setenv("DB_PASSWORD", "configured-pass")
    client = TestClient(webapp.app)
    resp = client.get("/healthz")
    assert resp.status_code == 200
    assert resp.json()["db_configured"] is True


def test_index_success_increments_hits_and_renders_html(monkeypatch):
    monkeypatch.setenv("DB_PASSWORD", "test-pass")
    monkeypatch.setenv("NODE_NAME", "k3s-worker-02")
    ctx, conn = _mock_psycopg_conn((42,))

    with patch("app.main.psycopg.connect", return_value=ctx):
        client = TestClient(webapp.app)
        resp = client.get("/")

    assert resp.status_code == 200
    assert "Server name:" in resp.text
    assert "k3s-worker-02" in resp.text
    assert "CONNECTED" in resp.text
    assert "42" in resp.text
    assert conn.execute.called
    assert webapp.TOTAL_HTTP_REQUESTS == 1
    assert webapp.TOTAL_DB_ERRORS == 0


def test_index_escapes_html_in_node_name(monkeypatch):
    monkeypatch.setenv("DB_PASSWORD", "test-pass")
    monkeypatch.setenv("NODE_NAME", "<script>alert(1)</script>")
    ctx, _ = _mock_psycopg_conn((1,))

    with patch("app.main.psycopg.connect", return_value=ctx):
        client = TestClient(webapp.app)
        resp = client.get("/")

    assert resp.status_code == 200
    assert "<script>alert(1)</script>" not in resp.text
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in resp.text


def test_index_fail_closed_when_password_missing(monkeypatch):
    monkeypatch.delenv("DB_PASSWORD", raising=False)
    client = TestClient(webapp.app)
    resp = client.get("/")
    assert resp.status_code == 503
    assert "ERROR (RuntimeError)" in resp.text
    assert webapp.TOTAL_DB_ERRORS == 1


def test_index_handles_db_connection_error_without_leaking_secret(monkeypatch):
    monkeypatch.setenv("DB_PASSWORD", "ultra-secret-password-123")
    with patch("app.main.psycopg.connect", side_effect=ConnectionError("refused")):
        client = TestClient(webapp.app)
        resp = client.get("/")

    assert resp.status_code == 503
    assert "ERROR (ConnectionError)" in resp.text
    assert "ultra-secret-password-123" not in resp.text
    assert webapp.TOTAL_DB_ERRORS == 1


def test_api_status_success(monkeypatch):
    monkeypatch.setenv("DB_PASSWORD", "test-pass")
    monkeypatch.setenv("NODE_NAME", "k3s-worker-01")
    ts = datetime(2026, 11, 25, 12, 0, 0, tzinfo=UTC)
    ctx, _ = _mock_psycopg_conn((99, ts))

    with patch("app.main.psycopg.connect", return_value=ctx):
        client = TestClient(webapp.app)
        resp = client.get("/api/status")

    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert data["db_status"] == "CONNECTED"
    assert data["total_hits"] == 99
    assert data["updated_at"] == ts.isoformat()


def test_api_status_db_error_returns_503(monkeypatch):
    monkeypatch.setenv("DB_PASSWORD", "test-pass")
    with patch("app.main.psycopg.connect", side_effect=TimeoutError("db timeout")):
        client = TestClient(webapp.app)
        resp = client.get("/api/status")

    assert resp.status_code == 503
    data = resp.json()
    assert data["status"] == "degraded"
    assert data["db_status"] == "ERROR (TimeoutError)"
    assert data["total_hits"] == -1


def test_metrics_exposes_prometheus_format(monkeypatch):
    monkeypatch.setenv("DB_PASSWORD", "test-pass")
    monkeypatch.setenv("NODE_NAME", "k3s-worker-01")
    ctx, _ = _mock_psycopg_conn((7,))

    with patch("app.main.psycopg.connect", return_value=ctx):
        client = TestClient(webapp.app)
        client.get("/")
        resp = client.get("/metrics")

    assert resp.status_code == 200
    assert "kltn_webapp_requests_total" in resp.text
    assert "kltn_webapp_db_errors_total" in resp.text
    assert "kltn_webapp_db_latency_ms" in resp.text
    assert 'node="k3s-worker-01"} 1' in resp.text


def test_init_schema_success_and_failure(monkeypatch):
    monkeypatch.setenv("DB_PASSWORD", "test-pass")
    webapp._SCHEMA_READY = False
    ctx, conn = _mock_psycopg_conn(None)
    with patch("app.main.psycopg.connect", return_value=ctx):
        assert webapp.init_schema() is True
        assert webapp._SCHEMA_READY is True
        assert conn.execute.call_count == 2

    webapp._SCHEMA_READY = False
    with patch("app.main.psycopg.connect", side_effect=OSError("unreachable")):
        assert webapp.init_schema() is False
        assert webapp._SCHEMA_READY is False


def test_lazy_schema_recovery_on_index(monkeypatch):
    monkeypatch.setenv("DB_PASSWORD", "test-pass")
    webapp._SCHEMA_READY = False
    ctx, conn = _mock_psycopg_conn((10,))
    with patch("app.main.psycopg.connect", return_value=ctx):
        client = TestClient(webapp.app)
        resp = client.get("/")
    assert resp.status_code == 200
    assert webapp._SCHEMA_READY is True
    assert conn.execute.call_count >= 2
