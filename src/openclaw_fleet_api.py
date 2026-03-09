"""纯 OpenClaw Fleet API（第四阶段）。

增强点：
- 支持从配置文件加载多机器定义
- 支持本机真实状态聚合 + 远端 API 最佳努力轮询
- 支持本机聊天闭环与远端占位转发模式
- 提供本机 Colima / Docker 可视化状态接口与控制动作

运行方式：
    python -m src.openclaw_fleet_api
"""
from __future__ import annotations

import json
import os
import platform
import socket
import subprocess
import time
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

import requests
from flask import Flask, jsonify, request

try:
    import uvicorn
    from uvicorn.middleware.wsgi import WSGIMiddleware
except Exception:  # pragma: no cover
    uvicorn = None
    WSGIMiddleware = None

APP_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.getenv("OPENCLAW_FLEET_DATA_DIR", APP_ROOT / "data"))
CONFIG_DIR = Path(os.getenv("OPENCLAW_FLEET_CONFIG_DIR", APP_ROOT / "config"))
DEFAULT_AGENT = "main"
LOCAL_MACHINE_ID = os.getenv("OPENCLAW_FLEET_MACHINE_ID", "local-main")
STATE_FILE = Path(os.getenv("OPENCLAW_FLEET_STATE_FILE", DATA_DIR / f"openclaw_fleet_state_{LOCAL_MACHINE_ID}.json"))
MACHINES_FILE = Path(os.getenv("OPENCLAW_FLEET_MACHINES_FILE", CONFIG_DIR / "openclaw_fleet_machines.json"))
MACHINES_EXAMPLE_FILE = CONFIG_DIR / "openclaw_fleet_machines.example.json"
MACHINE_CACHE_TTL = int(os.getenv("OPENCLAW_FLEET_MACHINE_CACHE_TTL", "8"))
LOCAL_MACHINE_NAME = os.getenv("OPENCLAW_FLEET_MACHINE_NAME", socket.gethostname())
LOCAL_MACHINE_ROLE = os.getenv("OPENCLAW_FLEET_MACHINE_ROLE", "host")
LOCAL_MACHINE_OWNER = os.getenv("OPENCLAW_FLEET_MACHINE_OWNER", "local")
LOCAL_MACHINE_TAGS = [tag.strip() for tag in os.getenv("OPENCLAW_FLEET_MACHINE_TAGS", "openclaw,local").split(",") if tag.strip()]
LOCAL_GATEWAY_URL = os.getenv("OPENCLAW_FLEET_GATEWAY_URL", "ws://127.0.0.1:18789")
LOCAL_DASHBOARD_URL = os.getenv("OPENCLAW_FLEET_DASHBOARD_URL", "http://127.0.0.1:18789/")
LOCAL_PROVIDER_BASE_URL = os.getenv("OPENCLAW_FLEET_PROVIDER_BASE_URL", "local-gateway")
LOCAL_PROVIDER_MODEL = os.getenv("OPENCLAW_FLEET_PROVIDER_MODEL", "default")
LOCAL_CONTEXT_WINDOW = int(os.getenv("OPENCLAW_FLEET_CONTEXT_WINDOW", "200000"))
LOCAL_MAX_TOKENS = int(os.getenv("OPENCLAW_FLEET_MAX_TOKENS", "4096"))
LOCAL_SANDBOX_ENABLED = os.getenv("OPENCLAW_FLEET_SANDBOX_ENABLED", "true").lower() in {"1", "true", "yes", "on"}
def http_get(url: str, timeout: int = 3):
    session = requests.Session()
    session.trust_env = False
    session.proxies = {"http": "", "https": ""}
    return session.get(url, timeout=timeout)


def http_post(url: str, json_payload: dict[str, Any] | None = None, timeout: int = 5):
    session = requests.Session()
    session.trust_env = False
    session.proxies = {"http": "", "https": ""}
    return session.post(url, json=json_payload or {}, timeout=timeout)


@dataclass
class FleetMachine:
    machine_id: str
    machine_name: str
    role: str
    owner: str
    tags: list[str]
    online_status: str
    last_heartbeat: str
    last_seen: str
    gateway: dict[str, Any]
    node: dict[str, Any]
    runtime: dict[str, Any]
    provider: dict[str, Any]
    sandbox: dict[str, Any]
    sessions: dict[str, Any]
    security: dict[str, Any]
    error: dict[str, Any]


class LocalFleetRepository:
    def __init__(self, state_file: Path = STATE_FILE, machines_file: Path = MACHINES_FILE):
        self.state_file = state_file
        self.machines_file = machines_file
        self.state_file.parent.mkdir(parents=True, exist_ok=True)
        self.machines_file.parent.mkdir(parents=True, exist_ok=True)
        if not self.state_file.exists():
            self._write_state({"sessions": self._default_sessions()})
        if not self.machines_file.exists() and MACHINES_EXAMPLE_FILE.exists():
            self.machines_file.write_text(MACHINES_EXAMPLE_FILE.read_text(encoding="utf-8"), encoding="utf-8")

    def _default_sessions(self) -> list[dict[str, Any]]:
        now = self._now()
        return [
            {
                "session_key": f"fleet:{LOCAL_MACHINE_ID}:{DEFAULT_AGENT}",
                "machine_id": LOCAL_MACHINE_ID,
                "agent_name": DEFAULT_AGENT,
                "channel": "direct",
                "last_message_time": now,
                "message_preview": "Fleet Console ready",
                "status": "idle",
                "messages": [
                    {
                        "role": "system",
                        "content": "OpenClaw Fleet local session initialized.",
                        "time": now,
                    }
                ],
            }
        ]

    def _now(self) -> str:
        return datetime.now().astimezone().isoformat(timespec="seconds")

    def _read_state(self) -> dict[str, Any]:
        if not self.state_file.exists():
            return {"sessions": self._default_sessions()}
        return json.loads(self.state_file.read_text(encoding="utf-8"))

    def _write_state(self, payload: dict[str, Any]) -> None:
        self.state_file.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    def _load_machine_configs(self) -> list[dict[str, Any]]:
        if not self.machines_file.exists():
            return []
        try:
            items = json.loads(self.machines_file.read_text(encoding="utf-8"))
            return [item for item in items if item.get("enabled", True)]
        except Exception:
            return []

    def _run_cmd(self, command: list[str], timeout: int = 10) -> tuple[int, str, str]:
        try:
            result = subprocess.run(command, capture_output=True, text=True, timeout=timeout, check=False)
            return result.returncode, result.stdout or "", result.stderr or ""
        except Exception as exc:
            return 1, "", str(exc)

    def _run_openclaw_status(self) -> str:
        _, stdout, stderr = self._run_cmd(["openclaw", "status"], timeout=12)
        return stdout + ("\n" + stderr if stderr else "")

    def _detect_flag(self, text: str, needles: list[str]) -> bool:
        hay = text.lower()
        return any(needle.lower() in hay for needle in needles)

    def _parse_security_counts(self, text: str) -> tuple[int, int, int]:
        critical = warn = info = 0
        for line in text.splitlines():
            if "Summary:" in line and "critical" in line and "warn" in line:
                normalized = line.replace("·", " ")
                parts = normalized.split()
                for idx, token in enumerate(parts):
                    if token == "critical" and idx > 0:
                        critical = int(parts[idx - 1])
                    elif token == "warn" and idx > 0:
                        warn = int(parts[idx - 1])
                    elif token == "info" and idx > 0:
                        info = int(parts[idx - 1])
                break
        return critical, warn, info

    def _node_version(self) -> str:
        _, stdout, _ = self._run_cmd(["node", "-v"], timeout=5)
        return stdout.strip() or "unknown"

    def _docker_ok(self) -> bool:
        code, _, _ = self._run_cmd(["docker", "version"], timeout=8)
        return code == 0

    def _docker_ok_cached(self) -> bool:
        cache_ts = getattr(self, "_docker_ok_cache_ts", 0.0)
        cache_val = getattr(self, "_docker_ok_cache", None)
        if cache_val is None or (time.time() - cache_ts > MACHINE_CACHE_TTL):
            cache_val = self._docker_ok()
            self._docker_ok_cache = cache_val
            self._docker_ok_cache_ts = time.time()
        return cache_val

    def _extract_version_hint(self, status_text: str) -> str:
        for line in status_text.splitlines():
            if "Gateway" in line and "app" in line:
                return line.strip()
            if "Update available" in line:
                return line.strip()
        return "unknown"

    def _build_local_machine(self) -> FleetMachine:
        now = self._now()
        state = self._read_state()
        sessions = state.get("sessions", [])
        status_text = getattr(self, "_status_text_cache", None)
        status_cache_ts = getattr(self, "_status_text_cache_ts", 0.0)
        if not status_text or (time.time() - status_cache_ts > MACHINE_CACHE_TTL):
            status_text = self._run_openclaw_status()
            self._status_text_cache = status_text
            self._status_text_cache_ts = time.time()
        gateway_ok = self._detect_flag(status_text, ["reachable", "Gateway reachable"])
        node_running = self._detect_flag(status_text, ["Node service", "running"])
        critical, warn, info = self._parse_security_counts(status_text)
        docker_ok = self._docker_ok_cached()
        last_error = ""
        error_layer = ""
        if critical > 0:
            last_error = f"security critical={critical}"
            error_layer = "security"
        elif warn > 0:
            last_error = f"security warn={warn}"
            error_layer = "security"

        return FleetMachine(
            machine_id=LOCAL_MACHINE_ID,
            machine_name=LOCAL_MACHINE_NAME,
            role=LOCAL_MACHINE_ROLE,
            owner=LOCAL_MACHINE_OWNER,
            tags=LOCAL_MACHINE_TAGS,
            online_status="online" if gateway_ok else "degraded",
            last_heartbeat=now,
            last_seen=now,
            gateway={
                "status": "running" if gateway_ok else "unreachable",
                "reachable": gateway_ok,
                "url": LOCAL_GATEWAY_URL,
                "dashboard_url": LOCAL_DASHBOARD_URL,
            },
            node={"status": "running" if node_running else "unknown"},
            runtime={
                "openclaw_version": self._extract_version_hint(status_text),
                "node_version": self._node_version(),
                "os": platform.platform(),
                "channel": "stable",
            },
            provider={
                "status": "ok" if gateway_ok else "unknown",
                "base_url": LOCAL_PROVIDER_BASE_URL,
                "model": LOCAL_PROVIDER_MODEL,
                "context_window": LOCAL_CONTEXT_WINDOW,
                "max_tokens": LOCAL_MAX_TOKENS,
            },
            sandbox={
                "enabled": LOCAL_SANDBOX_ENABLED,
                "status": "ok" if docker_ok else "docker_missing",
                "workspace_access": "rw",
                "docker_status": "ok" if docker_ok else "missing",
            },
            sessions={
                "active_count": len(sessions),
                "stuck_count": sum(1 for s in sessions if s.get("status") == "stuck"),
                "last_session_time": max((s.get("last_message_time", now) for s in sessions), default=now),
            },
            security={
                "critical": critical,
                "warn": warn,
                "info": info,
                "last_audit_time": now,
            },
            error={
                "last_error": last_error,
                "layer": error_layer,
                "time": now if last_error else "",
            },
        )

    def _fetch_remote_machine(self, config: dict[str, Any]) -> dict[str, Any] | None:
        api_base = (config.get("api_base") or "").rstrip("/")
        machine_id = config.get("machine_id", "unknown")
        if not api_base:
            return None
        cached = self._cached_remote_machine(machine_id)
        if cached is not None:
            return cached
        try:
            machine_resp = http_get(f"{api_base}/api/fleet/machines/{machine_id}", timeout=3)
            if machine_resp.status_code == 200:
                data = machine_resp.json()
                data.setdefault("machine_id", machine_id)
                data.setdefault("machine_name", config.get("machine_name", machine_id))
                data.setdefault("role", config.get("role", "test"))
                data.setdefault("owner", config.get("owner", "unknown"))
                data.setdefault("tags", config.get("tags", []))
                data.setdefault("gateway", {})
                data.setdefault("provider", {})
                data["gateway"].setdefault("url", config.get("gateway_url", ""))
                data["gateway"].setdefault("dashboard_url", config.get("dashboard_url", ""))
                data["provider"].setdefault("base_url", api_base)
                self._store_remote_machine_cache(machine_id, data)
                return data
        except Exception as exc:
            print(f"[fleet-api] remote machine fetch failed machine={machine_id} api={api_base} err={exc}")
            return None
        return None

    def _cached_remote_machine(self, machine_id: str) -> dict[str, Any] | None:
        cache = getattr(self, "_remote_machine_cache", {})
        item = cache.get(machine_id)
        if not item:
            return None
        if time.time() - item.get("ts", 0) > MACHINE_CACHE_TTL:
            return None
        return item.get("data")

    def _store_remote_machine_cache(self, machine_id: str, data: dict[str, Any]) -> None:
        cache = getattr(self, "_remote_machine_cache", {})
        cache[machine_id] = {"ts": time.time(), "data": data}
        self._remote_machine_cache = cache

    def _build_remote_stub(self, config: dict[str, Any]) -> dict[str, Any]:
        now = self._now()
        return asdict(
            FleetMachine(
                machine_id=config.get("machine_id", "unknown"),
                machine_name=config.get("machine_name", config.get("machine_id", "unknown")),
                role=config.get("role", "test"),
                owner=config.get("owner", "unknown"),
                tags=config.get("tags", []),
                online_status="unknown" if config.get("api_base") else "offline",
                last_heartbeat=now,
                last_seen=now,
                gateway={
                    "status": "unknown",
                    "reachable": False,
                    "url": config.get("gateway_url", ""),
                    "dashboard_url": config.get("dashboard_url", ""),
                },
                node={"status": "unknown"},
                runtime={
                    "openclaw_version": "unknown",
                    "node_version": "unknown",
                    "os": "unknown",
                    "channel": "stable",
                },
                provider={
                    "status": "unknown",
                    "base_url": config.get("api_base", ""),
                    "model": config.get("provider_model", "unknown"),
                    "context_window": 0,
                    "max_tokens": 0,
                },
                sandbox={
                    "enabled": bool(config.get("sandbox_enabled", False)),
                    "status": "unknown",
                    "workspace_access": "unknown",
                    "docker_status": "unknown",
                },
                sessions={
                    "active_count": 0,
                    "stuck_count": 0,
                    "last_session_time": now,
                },
                security={
                    "critical": 0,
                    "warn": 0,
                    "info": 0,
                    "last_audit_time": now,
                },
                error={
                    "last_error": "remote polling not reachable",
                    "layer": "provider",
                    "time": now,
                },
            )
        )

    def list_machines(self) -> dict[str, Any]:
        configs = self._load_machine_configs()
        local_machine = asdict(self._build_local_machine())
        machines = [local_machine]
        remote_configs = [cfg for cfg in configs if cfg.get("machine_id") != LOCAL_MACHINE_ID]
        remote_results: list[dict[str, Any]] = []
        for config in remote_configs:
            remote_machine = self._fetch_remote_machine(config)
            remote_results.append(remote_machine or self._build_remote_stub(config))
        machines.extend(remote_results)

        online = sum(1 for machine in machines if machine["online_status"] == "online")
        degraded = sum(1 for machine in machines if machine["online_status"] in {"degraded", "unknown"})
        offline = sum(1 for machine in machines if machine["online_status"] == "offline")
        return {
            "generated_at": self._now(),
            "total": len(machines),
            "online": online,
            "degraded": degraded,
            "offline": offline,
            "machines": machines,
        }

    def get_fleet_summary(self) -> dict[str, Any]:
        payload = self.list_machines()
        machines = payload.get("machines", [])
        alerting = []
        for machine in machines:
            issues: list[str] = []
            if machine.get("online_status") in {"degraded", "offline", "unknown"}:
                issues.append(f"online={machine.get('online_status')}")
            if machine.get("security", {}).get("critical", 0) > 0:
                issues.append(f"security_critical={machine.get('security', {}).get('critical', 0)}")
            if machine.get("security", {}).get("warn", 0) > 0:
                issues.append(f"security_warn={machine.get('security', {}).get('warn', 0)}")
            if machine.get("error", {}).get("last_error"):
                issues.append(machine.get("error", {}).get("last_error"))
            if issues:
                alerting.append(
                    {
                        "machine_id": machine.get("machine_id"),
                        "machine_name": machine.get("machine_name"),
                        "role": machine.get("role"),
                        "issues": issues,
                        "last_seen": machine.get("last_seen"),
                    }
                )

        return {
            "generated_at": payload.get("generated_at", self._now()),
            "fleet": {
                "total": payload.get("total", 0),
                "online": payload.get("online", 0),
                "degraded": payload.get("degraded", 0),
                "offline": payload.get("offline", 0),
                "alerting": len(alerting),
            },
            "alerting_machines": alerting,
        }

    def get_machine(self, machine_id: str) -> dict[str, Any] | None:
        if machine_id == LOCAL_MACHINE_ID:
            return asdict(self._build_local_machine())
        for machine in self.list_machines().get("machines", []):
            if machine.get("machine_id") == machine_id:
                return machine
        return None

    def get_agents(self, machine_id: str) -> dict[str, Any] | None:
        if machine_id == LOCAL_MACHINE_ID:
            return {
                "machine_id": machine_id,
                "agents": [
                    {
                        "agent_name": DEFAULT_AGENT,
                        "model": LOCAL_PROVIDER_MODEL,
                        "sandbox_enabled": LOCAL_SANDBOX_ENABLED,
                        "last_heartbeat": self._now(),
                    }
                ],
            }

        machine = self.get_machine(machine_id)
        if not machine:
            return None
        api_base = (machine.get("provider", {}).get("base_url") or "").rstrip("/")
        if api_base.startswith("http"):
            try:
                response = http_get(f"{api_base}/api/fleet/machines/{machine_id}/agents", timeout=3)
                if response.status_code == 200:
                    return response.json()
            except Exception:
                pass
        return {
            "machine_id": machine_id,
            "agents": [
                {
                    "agent_name": "main",
                    "model": machine.get("provider", {}).get("model", "unknown"),
                    "sandbox_enabled": machine.get("sandbox", {}).get("enabled", False),
                    "last_heartbeat": machine.get("last_heartbeat", self._now()),
                }
            ],
        }

    def list_sessions(self, machine_id: str, agent_name: str) -> dict[str, Any] | None:
        if agent_name != DEFAULT_AGENT:
            return None
        if machine_id == LOCAL_MACHINE_ID:
            state = self._read_state()
            sessions = state.get("sessions", [])
            return {
                "machine_id": machine_id,
                "agent_name": agent_name,
                "sessions": [
                    {
                        "session_key": item["session_key"],
                        "channel": item.get("channel", "direct"),
                        "last_message_time": item.get("last_message_time", ""),
                        "message_preview": item.get("message_preview", ""),
                        "status": item.get("status", "idle"),
                    }
                    for item in sessions
                    if item.get("machine_id") == machine_id and item.get("agent_name") == agent_name
                ],
            }

        machine = self.get_machine(machine_id)
        if not machine:
            return None
        api_base = (machine.get("provider", {}).get("base_url") or "").rstrip("/")
        if api_base.startswith("http"):
            try:
                response = http_get(
                    f"{api_base}/api/fleet/machines/{machine_id}/agents/{agent_name}/sessions",
                    timeout=3,
                )
                if response.status_code == 200:
                    return response.json()
            except Exception:
                pass
        now = self._now()
        return {
            "machine_id": machine_id,
            "agent_name": agent_name,
            "sessions": [
                {
                    "session_key": f"fleet:{machine_id}:main",
                    "channel": "direct",
                    "last_message_time": now,
                    "message_preview": "remote forwarding placeholder",
                    "status": "idle",
                }
            ],
        }

    def get_messages(self, session_key: str) -> dict[str, Any] | None:
        state = self._read_state()
        for session in state.get("sessions", []):
            if session.get("session_key") == session_key:
                return {"session_key": session_key, "messages": session.get("messages", [])}

        parts = session_key.split(":")
        if len(parts) >= 3:
            machine_id = parts[1]
            if machine_id == LOCAL_MACHINE_ID:
                state = self._read_state()
                state.setdefault("sessions", []).append(
                    {
                        "session_key": session_key,
                        "machine_id": machine_id,
                        "agent_name": DEFAULT_AGENT,
                        "channel": "direct",
                        "last_message_time": self._now(),
                        "message_preview": "Fleet Console ready",
                        "status": "idle",
                        "messages": [
                            {
                                "role": "system",
                                "content": "OpenClaw Fleet local session initialized.",
                                "time": self._now(),
                            }
                        ],
                    }
                )
                self._write_state(state)
                return self.get_messages(session_key)
            machine = self.get_machine(machine_id)
            api_base = ((machine or {}).get("provider", {}).get("base_url") or "").rstrip("/")
            if api_base.startswith("http"):
                try:
                    response = http_get(f"{api_base}/api/fleet/sessions/{session_key}/messages", timeout=3)
                    if response.status_code == 200:
                        return response.json()
                except Exception:
                    pass
            return {
                "session_key": session_key,
                "messages": [
                    {
                        "role": "system",
                        "content": "Remote machine session placeholder. Real forwarding target is not reachable yet.",
                        "time": self._now(),
                    }
                ],
            }
        return None

    def append_message(self, session_key: str, content: str) -> dict[str, Any] | None:
        state = self._read_state()
        now = self._now()
        for session in state.get("sessions", []):
            if session.get("session_key") == session_key:
                session.setdefault("messages", []).append({"role": "user", "content": content, "time": now})
                session["last_message_time"] = now
                session["message_preview"] = content[:80]
                session["status"] = "active"
                session["messages"].append(
                    {
                        "role": "assistant",
                        "content": f"[local-fleet-echo] 已接收消息：{content}",
                        "time": now,
                    }
                )
                self._write_state(state)
                mode = "local" if session.get("machine_id") == LOCAL_MACHINE_ID and LOCAL_MACHINE_ID == "local-main" else "remote-forward"
                return {"status": "accepted", "session_key": session_key, "mode": mode}

        parts = session_key.split(":")
        if len(parts) >= 3:
            machine_id = parts[1]
            if machine_id == LOCAL_MACHINE_ID:
                state.setdefault("sessions", []).append(
                    {
                        "session_key": session_key,
                        "machine_id": machine_id,
                        "agent_name": DEFAULT_AGENT,
                        "channel": "direct",
                        "last_message_time": now,
                        "message_preview": content[:80],
                        "status": "active",
                        "messages": [
                            {"role": "system", "content": "OpenClaw Fleet local session initialized.", "time": now},
                            {"role": "user", "content": content, "time": now},
                            {"role": "assistant", "content": f"[local-fleet-echo] 已接收消息：{content}", "time": now},
                        ],
                    }
                )
                self._write_state(state)
                return {"status": "accepted", "session_key": session_key, "mode": "remote-forward"}
            machine = self.get_machine(machine_id)
            api_base = ((machine or {}).get("provider", {}).get("base_url") or "").rstrip("/")
            if api_base.startswith("http"):
                try:
                    response = http_post(
                        f"{api_base}/api/fleet/sessions/{session_key}/messages",
                        json_payload={"message": content},
                        timeout=5,
                    )
                    if response.status_code == 200:
                        payload = response.json()
                        payload.setdefault("mode", "remote-forward")
                        return payload
                except Exception:
                    pass
            return {"status": "accepted", "session_key": session_key, "mode": "remote-placeholder"}
        return None

    def get_colima_status(self) -> dict[str, Any]:
        now = self._now()
        code, stdout, stderr = self._run_cmd(["colima", "status"], timeout=8)
        installed = not (code != 0 and "not found" in stderr.lower())
        running = code == 0 and "running" in stdout.lower()
        docker_ok = self._docker_ok()
        docker_ps_code, docker_ps_stdout, docker_ps_stderr = self._run_cmd(
            ["docker", "ps", "--format", "{{.Names}}|{{.Image}}|{{.Status}}"], timeout=8
        )
        containers = []
        if docker_ps_code == 0:
            for line in docker_ps_stdout.splitlines():
                if not line.strip():
                    continue
                name, image, status = (line.split("|", 2) + ["", "", ""])[:3]
                containers.append({"name": name, "image": image, "status": status})

        docker_info_code, docker_info_stdout, docker_info_stderr = self._run_cmd(["docker", "info"], timeout=8)
        return {
            "generated_at": now,
            "colima": {
                "installed": installed,
                "running": running,
                "raw_status": stdout.strip() or stderr.strip(),
                "actions": ["status", "start", "stop", "restart"],
            },
            "docker": {
                "available": docker_ok,
                "info_ok": docker_info_code == 0,
                "raw_info": docker_info_stdout[:2000] if docker_info_code == 0 else docker_info_stderr[:2000],
            },
            "containers": containers,
            "openclaw_containers": [
                c for c in containers if "openclaw" in c["name"].lower() or "openclaw" in c["image"].lower()
            ],
        }

    def colima_action(self, action: str) -> dict[str, Any]:
        allowed = {"start", "stop", "restart", "status"}
        if action not in allowed:
            return {"error": True, "code": "INVALID_ACTION", "message": action}
        if action == "status":
            return {"status": "ok", "action": action, "result": self.get_colima_status()}
        code, stdout, stderr = self._run_cmd(["colima", action], timeout=120)
        return {
            "status": "ok" if code == 0 else "error",
            "action": action,
            "exit_code": code,
            "stdout": stdout[-4000:],
            "stderr": stderr[-4000:],
            "result": self.get_colima_status(),
        }

    def get_machine_infra(self, machine_id: str) -> dict[str, Any] | None:
        if machine_id == LOCAL_MACHINE_ID:
            payload = self.get_colima_status()
            payload["machine_id"] = machine_id
            payload["mode"] = "local"
            return payload

        machine = self.get_machine(machine_id)
        if not machine:
            return None
        api_base = ((machine or {}).get("provider", {}).get("base_url") or "").rstrip("/")
        if api_base.startswith("http"):
            try:
                response = http_get(f"{api_base}/api/fleet/infra/colima", timeout=4)
                if response.status_code == 200:
                    payload = response.json()
                    payload["machine_id"] = machine_id
                    payload["mode"] = "remote-forward"
                    return payload
            except Exception:
                pass
        return {
            "machine_id": machine_id,
            "mode": "remote-placeholder",
            "generated_at": self._now(),
            "colima": {
                "installed": False,
                "running": False,
                "raw_status": "remote infra target not reachable",
                "actions": ["status", "start", "stop", "restart"],
            },
            "docker": {
                "available": False,
                "info_ok": False,
                "raw_info": "remote infra target not reachable",
            },
            "containers": [],
            "openclaw_containers": [],
        }

    def machine_colima_action(self, machine_id: str, action: str) -> dict[str, Any] | None:
        if machine_id == LOCAL_MACHINE_ID:
            payload = self.colima_action(action)
            payload["machine_id"] = machine_id
            payload.setdefault("mode", "local")
            return payload

        machine = self.get_machine(machine_id)
        if not machine:
            return None
        api_base = ((machine or {}).get("provider", {}).get("base_url") or "").rstrip("/")
        if api_base.startswith("http"):
            try:
                response = http_post(f"{api_base}/api/fleet/infra/colima/{action}", json_payload={}, timeout=120)
                if response.status_code == 200:
                    payload = response.json()
                    payload["machine_id"] = machine_id
                    payload.setdefault("mode", "remote-forward")
                    return payload
            except Exception:
                pass
        return {
            "status": "error",
            "machine_id": machine_id,
            "mode": "remote-placeholder",
            "action": action,
            "stderr": "remote infra target not reachable",
            "result": self.get_machine_infra(machine_id),
        }


repo = LocalFleetRepository()
app = Flask(__name__)


@app.route("/api/fleet/health", methods=["GET"])
def fleet_health():
    return jsonify({"status": "ok", "service": "openclaw-fleet-api"})


@app.route("/api/fleet/summary", methods=["GET"])
def fleet_summary():
    return jsonify(repo.get_fleet_summary())


@app.route("/api/fleet/machines", methods=["GET"])
def fleet_machines():
    return jsonify(repo.list_machines())


@app.route("/api/fleet/machines/<machine_id>", methods=["GET"])
def fleet_machine(machine_id: str):
    machine = repo.get_machine(machine_id)
    if not machine:
        return jsonify({"error": True, "code": "MACHINE_NOT_FOUND", "message": machine_id}), 404
    return jsonify(machine)


@app.route("/api/fleet/machines/<machine_id>/agents", methods=["GET"])
def fleet_agents(machine_id: str):
    result = repo.get_agents(machine_id)
    if not result:
        return jsonify({"error": True, "code": "AGENT_NOT_FOUND", "message": machine_id}), 404
    return jsonify(result)


@app.route("/api/fleet/machines/<machine_id>/agents/<agent_name>/sessions", methods=["GET"])
def fleet_sessions(machine_id: str, agent_name: str):
    result = repo.list_sessions(machine_id, agent_name)
    if not result:
        return jsonify({"error": True, "code": "SESSION_LIST_UNAVAILABLE", "message": machine_id}), 404
    return jsonify(result)


@app.route("/api/fleet/sessions/<session_key>/messages", methods=["GET"])
def fleet_messages(session_key: str):
    result = repo.get_messages(session_key)
    if not result:
        return jsonify({"error": True, "code": "SESSION_NOT_FOUND", "message": session_key}), 404
    return jsonify(result)


@app.route("/api/fleet/sessions/<session_key>/messages", methods=["POST"])
def fleet_send_message(session_key: str):
    payload = request.get_json(silent=True) or {}
    message = (payload.get("message") or payload.get("content") or "").strip()
    if not message:
        return jsonify({"error": True, "code": "INVALID_REQUEST", "message": "message is required"}), 400
    result = repo.append_message(session_key, message)
    if not result:
        return jsonify({"error": True, "code": "SESSION_NOT_FOUND", "message": session_key}), 404
    return jsonify(result)


@app.route("/api/fleet/infra/colima", methods=["GET"])
def fleet_colima_status():
    return jsonify(repo.get_colima_status())


@app.route("/api/fleet/machines/<machine_id>/infra/colima", methods=["GET"])
def fleet_machine_colima_status(machine_id: str):
    result = repo.get_machine_infra(machine_id)
    if not result:
        return jsonify({"error": True, "code": "MACHINE_NOT_FOUND", "message": machine_id}), 404
    return jsonify(result)


@app.route("/api/fleet/infra/colima/<action>", methods=["POST"])
def fleet_colima_action(action: str):
    result = repo.colima_action(action)
    status_code = 400 if result.get("error") else 200
    return jsonify(result), status_code


@app.route("/api/fleet/machines/<machine_id>/infra/colima/<action>", methods=["POST"])
def fleet_machine_colima_action(machine_id: str, action: str):
    result = repo.machine_colima_action(machine_id, action)
    if not result:
        return jsonify({"error": True, "code": "MACHINE_NOT_FOUND", "message": machine_id}), 404
    status_code = 400 if result.get("error") else 200
    return jsonify(result), status_code


def run(host: str = "127.0.0.1", port: int = 8765, debug: bool = False, server: str = "auto") -> None:
    selected = server
    if selected == "auto":
        selected = "uvicorn" if uvicorn and WSGIMiddleware else "flask"

    if selected == "uvicorn" and uvicorn and WSGIMiddleware:
        uvicorn.run(WSGIMiddleware(app), host=host, port=port, log_level="info")
        return

    app.run(host=host, port=port, debug=debug)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Run OpenClaw Fleet API")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--debug", action="store_true")
    parser.add_argument("--server", default="auto", choices=["auto", "flask", "uvicorn"])
    args = parser.parse_args()
    run(host=args.host, port=args.port, debug=args.debug, server=args.server)
