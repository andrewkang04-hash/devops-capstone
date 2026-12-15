"""taskapi: a small to-do API that exists so we have something real to ship and operate."""

import json
import logging
import os
import random
import time
from contextlib import asynccontextmanager

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Request, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from pydantic import BaseModel, Field
from sqlalchemy import delete, insert, select, text, update

from app import db

APP_VERSION = os.getenv("APP_VERSION", "dev")
# Fraction of /tasks requests that fail on purpose. Used for the incident drill in Phase 11.
FAILURE_RATE = float(os.getenv("FAILURE_RATE", "0"))


class JsonFormatter(logging.Formatter):
    """One JSON object per log line, so log tools can parse fields."""

    def format(self, record: logging.LogRecord) -> str:
        entry = {
            "time": self.formatTime(record, "%Y-%m-%dT%H:%M:%S%z"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        entry.update(getattr(record, "extra_fields", {}))
        return json.dumps(entry)


handler = logging.StreamHandler()
handler.setFormatter(JsonFormatter())
logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"), handlers=[handler], force=True)
log = logging.getLogger("taskapi")

REQUESTS = Counter("http_requests_total", "HTTP requests handled", ["method", "route", "status"])
LATENCY = Histogram(
    "http_request_duration_seconds", "HTTP request duration in seconds", ["method", "route"]
)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    db.connect(os.getenv("DATABASE_URL", "sqlite:///./tasks.db"))
    log.info("started", extra={"extra_fields": {"version": APP_VERSION}})
    yield
    db.disconnect()


app = FastAPI(title="taskapi", version=APP_VERSION, lifespan=lifespan)


@app.middleware("http")
async def observe(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    # Label by route template ("/tasks/{task_id}"), not raw path, to keep metric cardinality low.
    route = getattr(request.scope.get("route"), "path", "unmatched")
    elapsed = time.perf_counter() - start
    REQUESTS.labels(request.method, route, str(response.status_code)).inc()
    LATENCY.labels(request.method, route).observe(elapsed)
    if route not in ("/metrics", "/healthz", "/readyz"):
        log.info(
            "request",
            extra={
                "extra_fields": {
                    "method": request.method,
                    "path": request.url.path,
                    "status": response.status_code,
                    "duration_ms": round(elapsed * 1000, 1),
                }
            },
        )
    return response


def maybe_fail():
    """Fail a share of requests on purpose when FAILURE_RATE is above 0 (incident drill)."""
    if FAILURE_RATE and random.random() < FAILURE_RATE:
        raise HTTPException(status_code=500, detail="injected failure")


tasks_router = APIRouter(prefix="/tasks", dependencies=[Depends(maybe_fail)])


class TaskIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)


class TaskPatch(BaseModel):
    done: bool


@app.get("/")
def root():
    return {"service": "taskapi", "version": APP_VERSION}


@app.get("/healthz")
def healthz():
    """Liveness: the process is up. Never checks dependencies."""
    return {"status": "ok"}


@app.get("/readyz")
def readyz():
    """Readiness: we can serve traffic, which means the database answers."""
    try:
        with db.engine().connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception as exc:  # any DB failure means "not ready"
        log.warning("not ready", extra={"extra_fields": {"error": str(exc)}})
        raise HTTPException(status_code=503, detail="database unavailable") from exc
    return {"status": "ready"}


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@tasks_router.get("")
def list_tasks():
    with db.engine().connect() as conn:
        rows = conn.execute(select(db.tasks).order_by(db.tasks.c.id)).mappings().all()
    return [dict(r) for r in rows]


@tasks_router.post("", status_code=201)
def create_task(task: TaskIn):
    with db.engine().begin() as conn:
        result = conn.execute(insert(db.tasks).values(title=task.title, done=False))
        task_id = result.inserted_primary_key[0]
    return {"id": task_id, "title": task.title, "done": False}


@tasks_router.patch("/{task_id}")
def patch_task(task_id: int, patch: TaskPatch):
    with db.engine().begin() as conn:
        result = conn.execute(
            update(db.tasks).where(db.tasks.c.id == task_id).values(done=patch.done)
        )
        if result.rowcount == 0:
            raise HTTPException(status_code=404, detail="task not found")
        row = conn.execute(select(db.tasks).where(db.tasks.c.id == task_id)).mappings().one()
    return dict(row)


@tasks_router.delete("/{task_id}", status_code=204)
def delete_task(task_id: int):
    with db.engine().begin() as conn:
        result = conn.execute(delete(db.tasks).where(db.tasks.c.id == task_id))
    if result.rowcount == 0:
        raise HTTPException(status_code=404, detail="task not found")
    return Response(status_code=204)


app.include_router(tasks_router)
