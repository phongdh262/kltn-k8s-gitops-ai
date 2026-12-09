from __future__ import annotations

import html
import logging
import os
import socket
import threading
import time
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Any, Literal

import psycopg
from fastapi import FastAPI, Response
from fastapi.responses import HTMLResponse, JSONResponse, PlainTextResponse
from pydantic import BaseModel, Field, field_validator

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


class NoteCreate(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    severity: Literal["INFO", "WARNING", "CRITICAL"] = "INFO"

    @field_validator("title")
    @classmethod
    def strip_non_empty(cls, value: str) -> str:
        cleaned = " ".join(value.strip().split())
        if not cleaned:
            raise ValueError("Title must not be empty")
        return cleaned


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
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS ops_notes (
                    id SERIAL PRIMARY KEY,
                    title VARCHAR(120) NOT NULL,
                    severity VARCHAR(16) NOT NULL DEFAULT 'INFO',
                    created_by_pod VARCHAR(128) NOT NULL,
                    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                )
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
    title="KLTN GitOps SRE Operations Web App",
    version="1.1.0",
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


@app.get("/api/notes")
def list_notes() -> JSONResponse:
    pod_name, node_name = get_runtime_identity()
    t0 = time.perf_counter()
    try:
        _ensure_schema_ready()
        with psycopg.connect(**get_connect_kwargs()) as conn:
            rows = conn.execute(
                "SELECT id, title, severity, created_by_pod, created_at "
                "FROM ops_notes ORDER BY id DESC LIMIT 20;"
            ).fetchall()
        latency_ms = (time.perf_counter() - t0) * 1000.0
        _record_request(latency_ms, db_error=False)
        items = [
            {
                "id": int(r[0]),
                "title": str(r[1]),
                "severity": str(r[2]),
                "created_by_pod": str(r[3]),
                "created_at": r[4].isoformat() if r[4] is not None else None,
            }
            for r in rows
        ]
        return JSONResponse(
            status_code=200,
            content={"items": items, "pod": pod_name, "node": node_name},
        )
    except Exception as exc:
        latency_ms = (time.perf_counter() - t0) * 1000.0
        _record_request(latency_ms, db_error=True)
        return JSONResponse(
            status_code=503,
            content={"detail": f"Database error ({type(exc).__name__})"},
        )


@app.post("/api/notes", status_code=201)
def create_note(payload: NoteCreate) -> JSONResponse:
    pod_name, node_name = get_runtime_identity()
    t0 = time.perf_counter()
    try:
        _ensure_schema_ready()
        with psycopg.connect(**get_connect_kwargs()) as conn:
            row = conn.execute(
                "INSERT INTO ops_notes (title, severity, created_by_pod) "
                "VALUES (%s, %s, %s) RETURNING id, title, severity, created_by_pod, created_at;",
                (payload.title, payload.severity, pod_name),
            ).fetchone()
        if not row:
            raise RuntimeError("Insert returned no row")
        latency_ms = (time.perf_counter() - t0) * 1000.0
        _record_request(latency_ms, db_error=False)
        return JSONResponse(
            status_code=201,
            content={
                "id": int(row[0]),
                "title": str(row[1]),
                "severity": str(row[2]),
                "created_by_pod": str(row[3]),
                "created_at": row[4].isoformat() if row[4] is not None else None,
                "served_by_node": node_name,
            },
        )
    except Exception as exc:
        latency_ms = (time.perf_counter() - t0) * 1000.0
        _record_request(latency_ms, db_error=True)
        return JSONResponse(
            status_code=503,
            content={"detail": f"Database error ({type(exc).__name__})"},
        )


@app.delete("/api/notes/{note_id}")
def delete_note(note_id: int) -> JSONResponse:
    t0 = time.perf_counter()
    try:
        _ensure_schema_ready()
        with psycopg.connect(**get_connect_kwargs()) as conn:
            row = conn.execute(
                "DELETE FROM ops_notes WHERE id = %s RETURNING id;",
                (note_id,),
            ).fetchone()
        latency_ms = (time.perf_counter() - t0) * 1000.0
        _record_request(latency_ms, db_error=False)
        if not row:
            return JSONResponse(status_code=404, content={"detail": "Note not found"})
        return JSONResponse(status_code=200, content={"deleted_id": int(row[0])})
    except Exception as exc:
        latency_ms = (time.perf_counter() - t0) * 1000.0
        _record_request(latency_ms, db_error=True)
        return JSONResponse(
            status_code=503,
            content={"detail": f"Database error ({type(exc).__name__})"},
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
  <title>KLTN K3s GitOps + AI SRE Operations</title>
  <style>
    body {{ font-family: system-ui, sans-serif; background: #0f172a; color: #f8fafc; display: flex; justify-content: center; padding: 36px 16px; margin: 0; }}
    .wrap {{ max-width: 680px; width: 100%; display: flex; flex-direction: column; gap: 20px; }}
    .card {{ background: #1e293b; border: 1px solid #334155; border-radius: 12px; padding: 24px 28px; box-shadow: 0 10px 25px rgba(0,0,0,0.35); }}
    h2, h3 {{ margin-top: 0; color: #38bdf8; }}
    .row {{ margin: 10px 0; font-size: 15px; }}
    code {{ background: #0f172a; padding: 3px 8px; border-radius: 6px; color: #e2e8f0; }}
    .badge {{ display: inline-block; padding: 3px 10px; border-radius: 999px; background: {badge_color}; color: #fff; font-weight: 600; font-size: 13px; }}
    form {{ display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 16px; }}
    input, select, button {{ border-radius: 8px; border: 1px solid #475569; padding: 9px 12px; font-size: 14px; background: #0f172a; color: #f8fafc; }}
    input {{ flex: 1; min-width: 220px; }}
    button {{ background: #0284c7; border-color: #0284c7; cursor: pointer; font-weight: 600; }}
    button:hover {{ background: #0369a1; }}
    .del-btn {{ background: #991b1b; border-color: #991b1b; padding: 4px 10px; font-size: 12px; }}
    .note-item {{ display: flex; justify-content: space-between; align-items: center; gap: 12px; padding: 10px 12px; border-radius: 8px; background: #0f172a; margin-bottom: 8px; }}
    .sev {{ font-size: 11px; font-weight: 700; padding: 2px 7px; border-radius: 6px; margin-right: 8px; }}
    .sev-INFO {{ background: #0369a1; }}
    .sev-WARNING {{ background: #b45309; }}
    .sev-CRITICAL {{ background: #b91c1c; }}
    .meta {{ color: #94a3b8; font-size: 12px; margin-top: 4px; }}
  </style>
</head>
<body>
  <div class="wrap">
    <div class="card">
      <h2>KLTN K3s GitOps &amp; WireGuard Operations</h2>
      <div class="row">&bull; Server name: <code>{safe_pod}</code></div>
      <div class="row">&bull; Worker Node: <code>{safe_node}</code></div>
      <div class="row">&bull; PostgreSQL (Master wg0): <span class="badge">{safe_status}</span></div>
      <div class="row">&bull; DB Round-trip Latency: <code>{latency_ms:.2f} ms</code></div>
      <div class="row">&bull; Total Persisted Visits: <code>{total_hits}</code></div>
    </div>
    <div class="card">
      <h3>Nhật ký Vận hành (PostgreSQL Ops Notes)</h3>
      <form id="note-form">
        <input id="note-title" type="text" maxlength="120" required placeholder="Ghi nhận sự kiện hoặc thao tác vận hành..." />
        <select id="note-sev">
          <option value="INFO">INFO</option>
          <option value="WARNING">WARNING</option>
          <option value="CRITICAL">CRITICAL</option>
        </select>
        <button type="submit">Lưu ghi chú</button>
      </form>
      <div id="notes-list" class="meta">Đang tải dữ liệu từ PostgreSQL...</div>
    </div>
  </div>
  <script>
    async function loadNotes() {{
      const list = document.getElementById("notes-list");
      try {{
        const res = await fetch("/api/notes");
        if (!res.ok) throw new Error("HTTP " + res.status);
        const data = await res.json();
        list.innerHTML = "";
        if (!data.items.length) {{
          list.textContent = "Chưa có bản ghi vận hành nào.";
          return;
        }}
        for (const item of data.items) {{
          const row = document.createElement("div");
          row.className = "note-item";
          const left = document.createElement("div");
          const sev = document.createElement("span");
          sev.className = "sev sev-" + item.severity;
          sev.textContent = item.severity;
          const title = document.createElement("span");
          title.textContent = item.title;
          const meta = document.createElement("div");
          meta.className = "meta";
          meta.textContent = "Pod: " + item.created_by_pod + " | " + (item.created_at || "");
          left.append(sev, title, meta);
          const del = document.createElement("button");
          del.className = "del-btn";
          del.textContent = "Xóa";
          del.onclick = async () => {{
            await fetch("/api/notes/" + item.id, {{ method: "DELETE" }});
            loadNotes();
          }};
          row.append(left, del);
          list.append(row);
        }}
      }} catch (err) {{
        list.textContent = "Không tải được nhật ký (" + err.message + ")";
      }}
    }}
    document.getElementById("note-form").onsubmit = async (e) => {{
      e.preventDefault();
      const input = document.getElementById("note-title");
      const sev = document.getElementById("note-sev").value;
      const res = await fetch("/api/notes", {{
        method: "POST",
        headers: {{ "Content-Type": "application/json" }},
        body: JSON.stringify({{ title: input.value, severity: sev }})
      }});
      if (res.ok) {{
        input.value = "";
        loadNotes();
      }}
    }};
    loadNotes();
  </script>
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
