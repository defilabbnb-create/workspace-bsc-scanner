from __future__ import annotations

import subprocess
import time
from typing import Any

from fastapi import FastAPI, Query
from pydantic import BaseModel

from system_probe import (
    ACCEPTANCE_COMMAND,
    clear_cache,
    get_containers_status,
    get_health_status,
    get_logs,
    get_network_status,
    get_overview_status,
    get_storage_status,
)

app = FastAPI(
    title="Colima Control Center API",
    version="0.2.0",
    description="FastAPI control layer for Colima / Docker / omxl / acceptance monitoring.",
)


class ContainerActionRequest(BaseModel):
    name: str


class LogsQuery(BaseModel):
    name: str
    tail: int = 120


def _run(command: list[str], timeout: int = 20) -> dict[str, Any]:
    try:
        completed = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        ok = completed.returncode == 0
        return {
            "status": "success" if ok else "error",
            "message": "command completed" if ok else "command failed",
            "updated_at": int(time.time()),
            "data": {
                "command": " ".join(command),
                "stdout": completed.stdout.strip(),
                "stderr": completed.stderr.strip(),
                "returncode": completed.returncode,
            },
        }
    except Exception as exc:
        return {
            "status": "error",
            "message": str(exc),
            "updated_at": int(time.time()),
            "data": {
                "command": " ".join(command),
                "stdout": "",
                "stderr": str(exc),
            },
        }


@app.get("/api/status/overview")
def status_overview() -> dict[str, Any]:
    return get_overview_status()


@app.get("/api/status/containers")
def status_containers() -> dict[str, Any]:
    return get_containers_status()


@app.get("/api/status/storage")
def status_storage() -> dict[str, Any]:
    return get_storage_status()


@app.get("/api/status/network")
def status_network() -> dict[str, Any]:
    return get_network_status()


@app.get("/api/status/health")
def status_health() -> dict[str, Any]:
    return get_health_status()


@app.get("/api/status/logs")
def status_logs(name: str = Query(...), tail: int = Query(120)) -> dict[str, Any]:
    return get_logs(name=name, tail=tail)


@app.post("/api/control/refresh")
def control_refresh() -> dict[str, Any]:
    return clear_cache()


@app.post("/api/control/container/start")
def control_container_start(payload: ContainerActionRequest) -> dict[str, Any]:
    return _run(["docker", "start", payload.name])


@app.post("/api/control/container/stop")
def control_container_stop(payload: ContainerActionRequest) -> dict[str, Any]:
    return _run(["docker", "stop", payload.name])


@app.post("/api/control/container/restart")
def control_container_restart(payload: ContainerActionRequest) -> dict[str, Any]:
    return _run(["docker", "restart", payload.name])


@app.post("/api/control/acceptance/run")
def control_acceptance_run() -> dict[str, Any]:
    return _run(ACCEPTANCE_COMMAND, timeout=120)


@app.get("/healthz")
def healthz() -> dict[str, str]:
    return {"status": "ok"}
