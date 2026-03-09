"""纯 OpenClaw Fleet 最小 API。

第一版目标：
- 提供本机 OpenClaw 状态的可扩展聚合接口
- 提供最小聊天会话/消息读写接口
- 不依赖业务项目数据表

运行方式：
    python -m src.openclaw_fleet_api

默认地址：
    http://127.0.0.1:8765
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
STATE_FILE = DATA_DIR / "openclaw_fleet_state.json"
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
    """本机 Fleet 数据仓库。

    第一版只聚合本机状态，并把聊天消息存到本地 JSON 文件。
    后续可以替换为远端多机采集器或集中式状态后端。
    """

    def __init__(self, state_file: Path = STATE_FILE):
        self.state_file = state_file
        self.state_file.parent.mkdir(parents=True, exist_ok=True)
        if not self.state_file.exists():
            self._write_state({"sessions": self._default_sessions()})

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
        self.state_file.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
        )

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
        except Exception as exc:  # pragma: no cover - defensive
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

    def _build_local_machine(self) -> FleetMachine:
        now = self._now()
        state = self._read_state()
        sessions = state.get("sessions", [])
        status_text = self._run_openclaw_status()
        gateway_ok = self._detect_flag(status_text, ["reachable", "Gateway reachable"])
        node_running = self._detect_flag(status_text, ["Node service", "running"])
        dashboard_url = "http://127.0.0.1:18789/"
        critical, warn, info = self._parse_security_counts(status_text)
        last_error = ""
        error_layer = ""
        if critical > 0:
            last_error = f"security critical={critical}"
            error_layer = "security"
        elif warn > 0:
            last_error = f"security warn={warn}"
            error_layer = "security"

        online_status = "online" if gateway_ok else "degraded"
        machine = FleetMachine(
            machine_id=DEFAULT_MACHINE_ID,
            machine_name=DEFAULT_MACHINE_NAME,
            role="host",
            owner="local",
            tags=["openclaw", "local"],
            online_status=online_status,
            last_heartbeat=now,
            last_seen=now,
            gateway={
                "status": "running" if gateway_ok else "unreachable",
                "reachable": gateway_ok,
                "url": "ws://127.0.0.1:18789",
                "dashboard_url": dashboard_url,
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
        return machine

    def _node_version(self) -> str:
        try:
            result = subprocess.run(["node", "-v"], capture_output=True, text=True, timeout=5)
            return (result.stdout or "").strip() or "unknown"
        except Exception:
            return "unknown"

    def _extract_version_hint(self, status_text: str) -> str:
        for line in status_text.splitlines():
            if "Gateway" in line and "app" in line:
                return line.strip()
            if "Update available" in line:
                return line.strip()
        return "unknown"

    def _docker_ok(self) -> bool:
        try:
            result = subprocess.run(["docker", "version"], capture_output=True, text=True, timeout=8)
            return result.returncode == 0
        except Exception:
            return False

    def list_machines(self) -> dict[str, Any]:
        machine = asdict(self._build_local_machine())
        online = 1 if machine["online_status"] == "online" else 0
        degraded = 1 if machine["online_status"] == "degraded" else 0
        offline = 1 if machine["online_status"] == "offline" else 0
        return {
            "generated_at": self._now(),
            "total": 1,
            "online": online,
            "degraded": degraded,
            "offline": offline,
            "machines": [machine],
        }

    def get_machine(self, machine_id: str) -> dict[str, Any] | None:
        machine = asdict(self._build_local_machine())
        return machine if machine_id == machine["machine_id"] else None

    def get_agents(self, machine_id: str) -> dict[str, Any] | None:
        if machine_id != DEFAULT_MACHINE_ID:
            return None
        now = self._now()
        return {
            "machine_id": machine_id,
            "agents": [
                {
                    "agent_name": DEFAULT_AGENT,
                    "model": "default",
                    "sandbox_enabled": True,
                    "last_heartbeat": now,
                }
            ],
        }

    def list_sessions(self, machine_id: str, agent_name: str) -> dict[str, Any] | None:
        if machine_id != DEFAULT_MACHINE_ID or agent_name != DEFAULT_AGENT:
            return None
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

    def get_messages(self, session_key: str) -> dict[str, Any] | None:
        state = self._read_state()
        for session in state.get("sessions", []):
            if session.get("session_key") == session_key:
                return {
                    "session_key": session_key,
                    "messages": session.get("messages", []),
                }
        return None

    def append_message(self, session_key: str, content: str) -> dict[str, Any] | None:
        state = self._read_state()
        now = self._now()
        for session in state.get("sessions", []):
            if session.get("session_key") == session_key:
                session.setdefault("messages", []).append(
                    {"role": "user", "content": content, "time": now}
                )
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
                return {"status": "accepted", "session_key": session_key}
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
