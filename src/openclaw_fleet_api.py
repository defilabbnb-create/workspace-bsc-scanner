"""纯 OpenClaw Fleet API（第二阶段）。

增强点：
- 支持从配置文件加载多机器定义
- 支持聚合本机 + 静态远端机器条目
- 聊天链路优先走本机持久化，保留真实转发扩展位

运行方式：
    python -m src.openclaw_fleet_api
"""
from __future__ import annotations

import json
import platform
import socket
import subprocess
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from flask import Flask, jsonify, request

APP_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = APP_ROOT / "data"
CONFIG_DIR = APP_ROOT / "config"
STATE_FILE = DATA_DIR / "openclaw_fleet_state.json"
MACHINES_FILE = CONFIG_DIR / "openclaw_fleet_machines.json"
MACHINES_EXAMPLE_FILE = CONFIG_DIR / "openclaw_fleet_machines.example.json"
DEFAULT_AGENT = "main"
DEFAULT_MACHINE_ID = "local-main"
DEFAULT_MACHINE_NAME = socket.gethostname()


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
                "session_key": "fleet:local:main",
                "machine_id": DEFAULT_MACHINE_ID,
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

    def _run_openclaw_status(self) -> str:
        try:
            result = subprocess.run(
                ["openclaw", "status"],
                capture_output=True,
                text=True,
                timeout=12,
                check=False,
            )
            return (result.stdout or "") + ("\n" + result.stderr if result.stderr else "")
        except Exception as exc:
            return f"openclaw status failed: {exc}"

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
        try:
            result = subprocess.run(["node", "-v"], capture_output=True, text=True, timeout=5)
            return (result.stdout or "").strip() or "unknown"
        except Exception:
            return "unknown"

    def _docker_ok(self) -> bool:
        try:
            result = subprocess.run(["docker", "version"], capture_output=True, text=True, timeout=8)
            return result.returncode == 0
        except Exception:
            return False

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
        status_text = self._run_openclaw_status()
        gateway_ok = self._detect_flag(status_text, ["reachable", "Gateway reachable"])
        node_running = self._detect_flag(status_text, ["Node service", "running"])
        critical, warn, info = self._parse_security_counts(status_text)
        last_error = ""
        error_layer = ""
        if critical > 0:
            last_error = f"security critical={critical}"
            error_layer = "security"
        elif warn > 0:
            last_error = f"security warn={warn}"
            error_layer = "security"

        return FleetMachine(
            machine_id=DEFAULT_MACHINE_ID,
            machine_name=DEFAULT_MACHINE_NAME,
            role="host",
            owner="local",
            tags=["openclaw", "local"],
            online_status="online" if gateway_ok else "degraded",
            last_heartbeat=now,
            last_seen=now,
            gateway={
                "status": "running" if gateway_ok else "unreachable",
                "reachable": gateway_ok,
                "url": "ws://127.0.0.1:18789",
                "dashboard_url": "http://127.0.0.1:18789/",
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
                "base_url": "local-gateway",
                "model": "default",
                "context_window": 200000,
                "max_tokens": 4096,
            },
            sandbox={
                "enabled": True,
                "status": "ok" if self._docker_ok() else "docker_missing",
                "workspace_access": "rw",
                "docker_status": "ok" if self._docker_ok() else "missing",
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
                    "last_error": "remote polling not enabled yet",
                    "layer": "provider",
                    "time": now,
                },
            )
        )

    def list_machines(self) -> dict[str, Any]:
        machines = [asdict(self._build_local_machine())]
        for config in self._load_machine_configs():
            if config.get("machine_id") == DEFAULT_MACHINE_ID:
                continue
            machines.append(self._build_remote_stub(config))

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

    def get_machine(self, machine_id: str) -> dict[str, Any] | None:
        for machine in self.list_machines().get("machines", []):
            if machine.get("machine_id") == machine_id:
                return machine
        return None

    def get_agents(self, machine_id: str) -> dict[str, Any] | None:
        if machine_id == DEFAULT_MACHINE_ID:
            return {
                "machine_id": machine_id,
                "agents": [
                    {
                        "agent_name": DEFAULT_AGENT,
                        "model": "default",
                        "sandbox_enabled": True,
                        "last_heartbeat": self._now(),
                    }
                ],
            }
        machine = self.get_machine(machine_id)
        if not machine:
            return None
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
        if machine_id == DEFAULT_MACHINE_ID:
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

        if session_key.startswith("fleet:"):
            return {
                "session_key": session_key,
                "messages": [
                    {
                        "role": "system",
                        "content": "Remote machine session placeholder. Real forwarding will be connected in the next phase.",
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
                return {"status": "accepted", "session_key": session_key, "mode": "local"}

        if session_key.startswith("fleet:"):
            return {"status": "accepted", "session_key": session_key, "mode": "remote-placeholder"}
        return None


repo = LocalFleetRepository()
app = Flask(__name__)


@app.route("/api/fleet/health", methods=["GET"])
def fleet_health():
    return jsonify({"status": "ok", "service": "openclaw-fleet-api"})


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
    message = (payload.get("message") or "").strip()
    if not message:
        return jsonify({"error": True, "code": "INVALID_REQUEST", "message": "message is required"}), 400
    result = repo.append_message(session_key, message)
    if not result:
        return jsonify({"error": True, "code": "SESSION_NOT_FOUND", "message": session_key}), 404
    return jsonify(result)


def run(host: str = "127.0.0.1", port: int = 8765, debug: bool = False) -> None:
    app.run(host=host, port=port, debug=debug)


if __name__ == "__main__":
    run()
