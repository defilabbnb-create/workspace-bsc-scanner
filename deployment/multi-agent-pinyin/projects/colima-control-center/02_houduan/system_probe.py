from __future__ import annotations

import json
import os
import shlex
import subprocess
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any, Callable

CACHE_TTL_SECONDS = 5
DEFAULT_OMXL_BASE_URL = os.getenv("OMXL_BASE_URL", "http://127.0.0.1:8000/v1/models")
DEFAULT_OMXL_API_KEY = os.getenv("OMXL_API_KEY", "3317")
ACCEPTANCE_COMMAND = [
    "bash",
    "deployment/multi-agent-pinyin/scripts/zongkong_dispatch.sh",
    "accept",
]


@dataclass
class ProbeResult:
    status: str
    message: str
    updated_at: int
    data: dict[str, Any]
    command: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "message": self.message,
            "updated_at": self.updated_at,
            "command": self.command,
            "data": self.data,
        }


_CACHE: dict[str, tuple[float, dict[str, Any]]] = {}


def _run(command: list[str], timeout: int = 8) -> tuple[bool, str, str]:
    try:
        completed = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        return completed.returncode == 0, completed.stdout.strip(), completed.stderr.strip()
    except Exception as exc:
        return False, "", str(exc)


def _cached(key: str, builder: Callable[[], dict[str, Any]]) -> dict[str, Any]:
    now = time.time()
    cached = _CACHE.get(key)
    if cached and now - cached[0] < CACHE_TTL_SECONDS:
        return cached[1]
    value = builder()
    _CACHE[key] = (now, value)
    return value


def _now() -> int:
    return int(time.time())


def _probe_colima() -> dict[str, Any]:
    cmd = ["colima", "status"]
    ok, stdout, stderr = _run(cmd)
    status = "running" if ok else "error"
    message = stdout or stderr or "colima status unavailable"
    return ProbeResult(
        status=status,
        message=message,
        updated_at=_now(),
        command=shlex.join(cmd),
        data={"raw": stdout},
    ).to_dict()


def _probe_docker_context() -> dict[str, Any]:
    cmd = ["docker", "context", "show"]
    ok, stdout, stderr = _run(cmd)
    return ProbeResult(
        status="healthy" if ok else "error",
        message=stdout or stderr or "docker context unavailable",
        updated_at=_now(),
        command=shlex.join(cmd),
        data={"context": stdout or "unknown"},
    ).to_dict()


def _probe_containers() -> dict[str, Any]:
    cmd = ["docker", "ps", "-a", "--format", "{{json .}}"]
    ok, stdout, stderr = _run(cmd)
    containers: list[dict[str, Any]] = []
    if ok and stdout:
        for line in stdout.splitlines():
            try:
                item = json.loads(line)
            except json.JSONDecodeError:
                item = {"raw": line}
            containers.append(item)
    return ProbeResult(
        status="healthy" if ok else "error",
        message=f"{len(containers)} containers" if ok else (stderr or "container listing failed"),
        updated_at=_now(),
        command=shlex.join(cmd),
        data={
            "items": containers,
            "total": len(containers),
            "running": sum(1 for item in containers if "Up" in str(item.get("Status", ""))),
            "exited": sum(1 for item in containers if "Exited" in str(item.get("Status", ""))),
        },
    ).to_dict()


def _probe_storage() -> dict[str, Any]:
    cmd = ["docker", "system", "df", "--format", "json"]
    ok, stdout, stderr = _run(cmd)
    data: dict[str, Any] = {"raw": stdout}
    if ok and stdout:
        try:
            data = json.loads(stdout)
        except json.JSONDecodeError:
            data = {"raw": stdout}
    return ProbeResult(
        status="healthy" if ok else "error",
        message="storage summary ready" if ok else (stderr or "storage summary unavailable"),
        updated_at=_now(),
        command=shlex.join(cmd),
        data=data,
    ).to_dict()


def _probe_network() -> dict[str, Any]:
    cmd = ["docker", "network", "ls", "--format", "{{json .}}"]
    ok, stdout, stderr = _run(cmd)
    items: list[dict[str, Any]] = []
    if ok and stdout:
        for line in stdout.splitlines():
            try:
                items.append(json.loads(line))
            except json.JSONDecodeError:
                items.append({"raw": line})
    return ProbeResult(
        status="healthy" if ok else "error",
        message=f"{len(items)} networks" if ok else (stderr or "network listing unavailable"),
        updated_at=_now(),
        command=shlex.join(cmd),
        data={"items": items},
    ).to_dict()


def _probe_omxl() -> dict[str, Any]:
    req = urllib.request.Request(DEFAULT_OMXL_BASE_URL)
    req.add_header("Authorization", f"Bearer {DEFAULT_OMXL_API_KEY}")
    try:
        with urllib.request.urlopen(req, timeout=5) as response:
            raw = response.read().decode("utf-8", errors="replace")
            payload = json.loads(raw)
            models = payload.get("data", []) if isinstance(payload, dict) else []
            return ProbeResult(
                status="healthy",
                message=f"{len(models)} models available",
                updated_at=_now(),
                command=f"GET {DEFAULT_OMXL_BASE_URL}",
                data={
                    "base_url": DEFAULT_OMXL_BASE_URL,
                    "models": models,
                    "total": len(models),
                },
            ).to_dict()
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        return ProbeResult(
            status="error",
            message=f"omxl http {exc.code}",
            updated_at=_now(),
            command=f"GET {DEFAULT_OMXL_BASE_URL}",
            data={"base_url": DEFAULT_OMXL_BASE_URL, "error": body},
        ).to_dict()
    except Exception as exc:
        return ProbeResult(
            status="error",
            message=str(exc),
            updated_at=_now(),
            command=f"GET {DEFAULT_OMXL_BASE_URL}",
            data={"base_url": DEFAULT_OMXL_BASE_URL},
        ).to_dict()


def _probe_acceptance() -> dict[str, Any]:
    ok, stdout, stderr = _run(ACCEPTANCE_COMMAND, timeout=120)
    return ProbeResult(
        status="healthy" if ok else "error",
        message="acceptance passed" if ok else "acceptance failed",
        updated_at=_now(),
        command=shlex.join(ACCEPTANCE_COMMAND),
        data={"stdout": stdout, "stderr": stderr},
    ).to_dict()


def get_overview_status() -> dict[str, Any]:
    return _cached(
        "overview",
        lambda: {
            "status": "healthy",
            "message": "overview aggregated",
            "updated_at": _now(),
            "data": {
                "colima": _probe_colima(),
                "docker_context": _probe_docker_context(),
                "containers": _probe_containers(),
                "omxl": _probe_omxl(),
                "acceptance": _probe_acceptance(),
            },
        },
    )


def get_containers_status() -> dict[str, Any]:
    return _cached("containers", _probe_containers)


def get_storage_status() -> dict[str, Any]:
    return _cached("storage", _probe_storage)


def get_network_status() -> dict[str, Any]:
    return _cached("network", _probe_network)


def get_health_status() -> dict[str, Any]:
    return _cached(
        "health",
        lambda: {
            "status": "healthy",
            "message": "health aggregated",
            "updated_at": _now(),
            "data": {
                "colima": _probe_colima(),
                "docker_context": _probe_docker_context(),
                "omxl": _probe_omxl(),
                "acceptance": _probe_acceptance(),
            },
        },
    )


def get_logs(name: str, tail: int = 120) -> dict[str, Any]:
    cmd = ["docker", "logs", f"--tail={max(1, min(tail, 500))}", name]
    ok, stdout, stderr = _run(cmd, timeout=12)
    return ProbeResult(
        status="healthy" if ok else "error",
        message="logs ready" if ok else "log fetch failed",
        updated_at=_now(),
        command=shlex.join(cmd),
        data={"name": name, "stdout": stdout, "stderr": stderr},
    ).to_dict()


def clear_cache() -> dict[str, Any]:
    _CACHE.clear()
    return {
        "status": "success",
        "message": "cache cleared",
        "updated_at": _now(),
        "data": {},
    }
