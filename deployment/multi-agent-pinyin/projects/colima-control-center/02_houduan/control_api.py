from __future__ import annotations

import subprocess
import time
from typing import Any

from fastapi import FastAPI, Query
from pydantic import BaseModel

from system_probe import (
    ACCEPTANCE_COMMAND,
    _aggregate_alerts,
    _get_cached_alerts,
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
    """获取容器状态，带降级处理"""
    try:
        return get_containers_status()
    except Exception as exc:
        return {
            "status": "error",
            "message": f"failed to get containers: {exc}",
            "updated_at": int(time.time()),
            "data": {"error": str(exc)},
        }


@app.get("/api/status/storage")
def status_storage() -> dict[str, Any]:
    """获取存储状态，带降级处理"""
    try:
        return get_storage_status()
    except Exception as exc:
        return {
            "status": "error",
            "message": f"failed to get storage: {exc}",
            "updated_at": int(time.time()),
            "data": {"error": str(exc)},
        }


@app.get("/api/status/network")
def status_network() -> dict[str, Any]:
    """获取网络状态，带降级处理"""
    try:
        return get_network_status()
    except Exception as exc:
        return {
            "status": "error",
            "message": f"failed to get network: {exc}",
            "updated_at": int(time.time()),
            "data": {"error": str(exc)},
        }


@app.get("/api/status/health")
def status_health() -> dict[str, Any]:
    return get_health_status()


@app.get("/api/status/logs")
def status_logs(name: str = Query(...), tail: int = Query(120)) -> dict[str, Any]:
    """获取容器日志，带降级处理"""
    try:
        return get_logs(name=name, tail=tail)
    except Exception as exc:
        return {
            "status": "error",
            "message": f"failed to get logs: {exc}",
            "updated_at": int(time.time()),
            "data": {"name": name, "error": str(exc)},
        }


@app.post("/api/control/refresh")
def control_refresh() -> dict[str, Any]:
    """刷新缓存，带降级处理"""
    try:
        return clear_cache()
    except Exception as exc:
        return {
            "status": "error",
            "message": f"failed to clear cache: {exc}",
            "updated_at": int(time.time()),
            "data": {"error": str(exc)},
        }


@app.post("/api/control/container/start")
def control_container_start(payload: ContainerActionRequest) -> dict[str, Any]:
    """启动容器，带降级处理"""
    try:
        return _run(["docker", "start", payload.name])
    except Exception as exc:
        return {
            "status": "error",
            "message": f"failed to start container: {exc}",
            "updated_at": int(time.time()),
            "data": {"command": f"docker start {payload.name}", "error": str(exc)},
        }


@app.post("/api/control/container/stop")
def control_container_stop(payload: ContainerActionRequest) -> dict[str, Any]:
    """停止容器，带降级处理"""
    try:
        return _run(["docker", "stop", payload.name])
    except Exception as exc:
        return {
            "status": "error",
            "message": f"failed to stop container: {exc}",
            "updated_at": int(time.time()),
            "data": {"command": f"docker stop {payload.name}", "error": str(exc)},
        }


@app.post("/api/control/container/restart")
def control_container_restart(payload: ContainerActionRequest) -> dict[str, Any]:
    """重启容器，带降级处理"""
    try:
        return _run(["docker", "restart", payload.name])
    except Exception as exc:
        return {
            "status": "error",
            "message": f"failed to restart container: {exc}",
            "updated_at": int(time.time()),
            "data": {"command": f"docker restart {payload.name}", "error": str(exc)},
        }


@app.post("/api/control/acceptance/run")
def control_acceptance_run() -> dict[str, Any]:
    """运行 acceptance 测试，带降级处理"""
    try:
        return _run(ACCEPTANCE_COMMAND, timeout=120)
    except Exception as exc:
        return {
            "status": "error",
            "message": f"failed to run acceptance: {exc}",
            "updated_at": int(time.time()),
            "data": {"command": " ".join(ACCEPTANCE_COMMAND), "error": str(exc)},
        }


@app.get("/healthz")
def healthz() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/alerts")
def get_alerts() -> dict[str, Any]:
    """获取所有告警聚合信息"""
    return _get_cached_alerts()


@app.post("/api/alerts/clear")
def clear_alerts(component: str | None = None) -> dict[str, Any]:
    """清除告警（可选按组件）"""
    from system_probe import clear_alerts as _clear_alerts
    
    _clear_alerts(component)
    return {
        "status": "success",
        "message": f"alerts cleared for component: {component}" if component else "all alerts cleared",
        "updated_at": int(time.time()),
    }
