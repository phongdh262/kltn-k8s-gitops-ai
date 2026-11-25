from __future__ import annotations

import html
import logging
import os
import socket
import threading
import time
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Any

import psycopg
from fastapi import FastAPI, Response
from fastapi.responses import HTMLResponse, JSONResponse, PlainTextResponse

logger = logging.getLogger("kltn_webapp")
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")

_METRICS_LOCK = threading.Lock()
TOTAL_HTTP_REQUESTS = 0
TOTAL_DB_ERRORS = 0
LAST_DB_LATENCY_MS = 0.0
_SCHEMA_READY = False


@dataclass(frozen=True)
class DBConfig:
    host: str
    port: int
    name: str
    user: str
    password: str
    connect_timeout: int = 2


def get_runtime_identity() -> tuple[str, str]:
    pod_name = socket.gethostname()
    node_name = os.getenv("NODE_NAME", "unknown-node")
    return pod_name, node_name


def get_db_config() -> DBConfig:
    return DBConfig(
        host=os.getenv("DB_HOST", "postgres-service.database.svc.cluster.local"),
        port=int(os.getenv("DB_PORT", "5432")),
        name=os.getenv("DB_NAME", "appdb"),
        user=os.getenv("DB_USER", "appuser"),
        password=os.getenv("DB_PASSWORD", ""),
        connect_timeout=int(os.getenv("DB_CONNECT_TIMEOUT", "2")),
    )


def get_connect_kwargs(cfg: DBConfig | None = None) -> dict[str, Any]:
    resolved = cfg or get_db_config()
    if not resolved.password:
        raise RuntimeError("DB_PASSWORD is not configured")
    return {
        "host": resolved.host,
        "port": resolved.port,
        "dbname": resolved.name,
        "user": resolved.user,
        "password": resolved.password,
        "connect_timeout": resolved.connect_timeout,
        "autocommit": True,
    }


def _record_request(latency_ms: float, *, db_error: bool = False) -> None:
    global TOTAL_HTTP_REQUESTS, TOTAL_DB_ERRORS, LAST_DB_LATENCY_MS
    with _METRICS_LOCK:
        TOTAL_HTTP_REQUESTS += 1
        if db_error:
            TOTAL_DB_ERRORS += 1
        LAST_DB_LATENCY_MS = round(latency_ms, 3)


def init_schema() -> bool:
    global _SCHEMA_READY
    try:
        conn_kwargs = get_connect_kwargs()
        with psycopg.connect(**conn_kwargs) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS traffic_counter (
                    id INT PRIMARY KEY DEFAULT 1,
                    total_hits BIGINT NOT NULL DEFAULT 0,
                    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                )
                """
            )
            conn.execute(
                """
                INSERT INTO traffic_counter (id, total_hits)
                VALUES (1, 0)
                ON CONFLICT (id) DO NOTHING
                """
            )
        _SCHEMA_READY = True
        return True
    except Exception as exc:
        logger.warning("Initial DB schema check warning: %s", type(exc).__name__)
        return False


def _ensure_schema_ready() -> None:
    if not _SCHEMA_READY:
        init_schema()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_schema()
    yield


app = FastAPI(
    title="KLTN GitOps Demo Web App",
    version="1.0.0",
    lifespan=lifespan,
)


@app.get("/healthz")
def healthz() -> dict[str, object]:
    pod_name, node_name = get_runtime_identity()
    cfg = get_db_config()
    return {
        "status": "ok",
        "pod": pod_name,
        "node": node_name,
        "db_configured": bool(cfg.password),
    }


@app.get("/api/status")
def api_status() -> JSONResponse:
    pod_name, node_name = get_runtime_identity()
    t0 = time.perf_counter()
    try:
        _ensure_schema_ready()
        with psycopg.connect(**get_connect_kwargs()) as conn:
            row = conn.execute(
                "SELECT total_hits, updated_at FROM traffic_counter WHERE id = 1;"
            ).fetchone()
        latency_ms = (time.perf_counter() - t0) * 1000.0
        _record_request(latency_ms, db_error=False)
        total_hits = int(row[0]) if row else 0
        updated_at = row[1].isoformat() if row and row[1] is not None else None
        return JSONResponse(
            status_code=200,
            content={
                "status": "ok",
                "pod": pod_name,
                "node": node_name,
                "db_status": "CONNECTED",
                "db_latency_ms": round(latency_ms, 2),
                "total_hits": total_hits,
                "updated_at": updated_at,
            },
        )
    except Exception as exc:
        latency_ms = (time.perf_counter() - t0) * 1000.0
        _record_request(latency_ms, db_error=True)
        return JSONResponse(
            status_code=503,
            content={
                "status": "degraded",
                "pod": pod_name,
                "node": node_name,
                "db_status": f"ERROR ({type(exc).__name__})",
                "db_latency_ms": round(latency_ms, 2),
                "total_hits": -1,
            },
        )


@app.get("/", response_class=HTMLResponse)
def index(response: Response) -> str:
    pod_name, node_name = get_runtime_identity()
    t0 = time.perf_counter()
    db_status = "CONNECTED"
    total_hits = -1
    db_error = False

    try:
        _ensure_schema_ready()
        with psycopg.connect(**get_connect_kwargs()) as conn:
            row = conn.execute(
                "UPDATE traffic_counter SET total_hits = total_hits + 1, updated_at = NOW() "
                "WHERE id = 1 RETURNING total_hits;"
            ).fetchone()
            if row:
                total_hits = int(row[0])
    except Exception as exc:
        db_error = True
        db_status = f"ERROR ({type(exc).__name__})"
        response.status_code = 503

    latency_ms = (time.perf_counter() - t0) * 1000.0
    _record_request(latency_ms, db_error=db_error)

    badge_color = "#10b981" if db_status == "CONNECTED" else "#ef4444"
    safe_pod = html.escape(pod_name)
    safe_node = html.escape(node_name)
    safe_status = html.escape(db_status)

    return f"""<!DOCTYPE html>
<html lang="vi">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>KLTN K3s GitOps + AI SRE Demo</title>
  <style>
    body {{ font-family: system-ui, sans-serif; background: #0f172a; color: #f8fafc; display: flex; justify-content: center; padding: 60px 16px; margin: 0; }}
    .card {{ background: #1e293b; border: 1px solid #334155; border-radius: 12px; padding: 28px 36px; max-width: 560px; width: 100%; box-shadow: 0 10px 25px rgba(0,0,0,0.4); }}
    h2 {{ margin-top: 0; color: #38bdf8; }}
    .row {{ margin: 12px 0; font-size: 15px; }}
    code {{ background: #0f172a; padding: 3px 8px; border-radius: 6px; color: #e2e8f0; }}
    .badge {{ display: inline-block; padding: 3px 10px; border-radius: 999px; background: {badge_color}; color: #fff; font-weight: 600; font-size: 13px; }}
  </style>
</head>
<body>
  <div class="card">
    <h2>KLTN K3s GitOps &amp; WireGuard Demo</h2>
    <div class="row">&bull; Server name: <code>{safe_pod}</code></div>
    <div class="row">&bull; Worker Node: <code>{safe_node}</code></div>
    <div class="row">&bull; PostgreSQL (Master wg0): <span class="badge">{safe_status}</span></div>
    <div class="row">&bull; DB Round-trip Latency: <code>{latency_ms:.2f} ms</code></div>
    <div class="row">&bull; Total Persisted Visits: <code>{total_hits}</code></div>
  </div>
</body>
</html>"""


@app.get("/metrics", response_class=PlainTextResponse)
def metrics() -> str:
    pod_name, node_name = get_runtime_identity()
    with _METRICS_LOCK:
        req_total = TOTAL_HTTP_REQUESTS
        err_total = TOTAL_DB_ERRORS
        last_latency = LAST_DB_LATENCY_MS
    return (
        "# HELP kltn_webapp_requests_total Total HTTP requests served\n"
        "# TYPE kltn_webapp_requests_total counter\n"
        f'kltn_webapp_requests_total{{pod="{pod_name}",node="{node_name}"}} {req_total}\n'
        "# HELP kltn_webapp_db_errors_total Total PostgreSQL connection errors\n"
        "# TYPE kltn_webapp_db_errors_total counter\n"
        f'kltn_webapp_db_errors_total{{pod="{pod_name}",node="{node_name}"}} {err_total}\n'
        "# HELP kltn_webapp_db_latency_ms Last PostgreSQL query round-trip latency in milliseconds\n"
        "# TYPE kltn_webapp_db_latency_ms gauge\n"
        f'kltn_webapp_db_latency_ms{{pod="{pod_name}",node="{node_name}"}} {last_latency}\n'
    )
