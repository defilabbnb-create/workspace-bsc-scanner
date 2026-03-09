#!/usr/bin/env python3
"""OpenClaw Fleet 网页版 / API 自动化回归脚本。

覆盖：
- Fleet API 健康检查
- 机器 / 汇总 / agents / sessions / messages
- 本地与远端转发消息发送
- Colima 基础设施接口
- Console Web 入口可达性

默认关闭代理继承，避免本机 VPN/HTTP 代理污染 127.0.0.1 回环请求。
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from dataclasses import dataclass
from typing import Any

import requests


@dataclass
class CheckResult:
    name: str
    ok: bool
    detail: str


class FleetWebRegression:
    def __init__(self, api_base: str, console_url: str, timeout: int = 8):
        self.api_base = api_base.rstrip("/")
        self.console_url = console_url.rstrip("/")
        self.timeout = timeout
        self.http = requests.Session()
        self.http.trust_env = False
        self.http.proxies = {"http": "", "https": ""}
        self.results: list[CheckResult] = []

    def record(self, name: str, ok: bool, detail: str) -> None:
        self.results.append(CheckResult(name=name, ok=ok, detail=detail))
        prefix = "PASS" if ok else "FAIL"
        print(f"[{prefix}] {name} :: {detail}")

    def get_json(self, path: str) -> dict[str, Any]:
        response = self.http.get(f"{self.api_base}{path}", timeout=self.timeout)
        response.raise_for_status()
        return response.json()

    def post_json(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        response = self.http.post(f"{self.api_base}{path}", json=payload, timeout=max(self.timeout, 15))
        response.raise_for_status()
        return response.json()

    def check_console(self) -> None:
        response = self.http.get(self.console_url, timeout=self.timeout)
        body = response.text[:12000]
        ok = response.status_code == 200 and ("Streamlit" in body or "OpenClaw" in body or "多机控制台" in body)
        self.record("console_root", ok, f"status={response.status_code} bytes={len(response.text)}")

    def check_health(self) -> None:
        data = self.get_json("/api/fleet/health")
        ok = data.get("status") == "ok"
        self.record("fleet_health", ok, json.dumps(data, ensure_ascii=False))

    def check_summary(self) -> dict[str, Any]:
        data = self.get_json("/api/fleet/summary")
        ok = "fleet" in data and "alerting_machines" in data
        self.record(
            "fleet_summary",
            ok,
            f"total={data.get('fleet', {}).get('total')} alerting={data.get('fleet', {}).get('alerting')}",
        )
        return data

    def check_machines(self) -> list[dict[str, Any]]:
        data = self.get_json("/api/fleet/machines")
        machines = data.get("machines", [])
        ok = len(machines) >= 1 and data.get("total") == len(machines)
        self.record("fleet_machines", ok, f"total={data.get('total')} online={data.get('online')}")
        return machines

    def check_machine_bundle(self, machine: dict[str, Any]) -> None:
        machine_id = machine["machine_id"]
        detail = self.get_json(f"/api/fleet/machines/{machine_id}")
        self.record(
            f"machine_detail:{machine_id}",
            detail.get("machine_id") == machine_id,
            f"status={detail.get('online_status')} model={detail.get('provider', {}).get('model')}",
        )

        agents = self.get_json(f"/api/fleet/machines/{machine_id}/agents")
        agent_list = agents.get("agents", [])
        self.record(
            f"machine_agents:{machine_id}",
            len(agent_list) >= 1,
            f"count={len(agent_list)} first_model={(agent_list[0] if agent_list else {}).get('model')}",
        )

        sessions = self.get_json(f"/api/fleet/machines/{machine_id}/agents/main/sessions")
        session_list = sessions.get("sessions", [])
        self.record(
            f"machine_sessions:{machine_id}",
            len(session_list) >= 1,
            f"count={len(session_list)} first={(session_list[0] if session_list else {}).get('session_key')}",
        )

        session_key = session_list[0]["session_key"] if session_list else f"fleet:{machine_id}:main"
        messages = self.get_json(f"/api/fleet/sessions/{session_key}/messages")
        self.record(
            f"machine_messages:{machine_id}",
            isinstance(messages.get("messages"), list),
            f"message_count={len(messages.get('messages', []))}",
        )

    def check_message_flow(self, machine_id: str, payload_key: str) -> None:
        session_key = f"fleet:{machine_id}:main"
        marker = f"web-regression-{machine_id}-{payload_key}-{int(time.time())}"
        result = self.post_json(f"/api/fleet/sessions/{session_key}/messages", {payload_key: marker})
        ok = result.get("status") == "accepted"
        self.record(
            f"post_message:{machine_id}:{payload_key}",
            ok,
            f"mode={result.get('mode')} session={result.get('session_key')}",
        )
        messages = self.get_json(f"/api/fleet/sessions/{session_key}/messages")
        found = any(msg.get("content") == marker for msg in messages.get("messages", []) if msg.get("role") == "user")
        self.record(
            f"post_message_verify:{machine_id}:{payload_key}",
            found,
            f"marker={marker}",
        )

    def check_infra(self, machine_id: str) -> None:
        payload = self.get_json(f"/api/fleet/machines/{machine_id}/infra/colima")
        ok = "colima" in payload and "docker" in payload
        self.record(
            f"infra:{machine_id}",
            ok,
            f"mode={payload.get('mode')} docker={payload.get('docker', {}).get('available')}",
        )

    def run(self) -> int:
        try:
            self.check_console()
            self.check_health()
            self.check_summary()
            machines = self.check_machines()
            machine_ids = [m.get("machine_id") for m in machines]
            for machine in machines:
                self.check_machine_bundle(machine)
                self.check_infra(machine["machine_id"])

            if "local-main" in machine_ids:
                self.check_message_flow("local-main", "message")
            if "a1-test" in machine_ids:
                self.check_message_flow("a1-test", "content")
            if "a2-test" in machine_ids:
                self.check_message_flow("a2-test", "message")
        except Exception as exc:
            self.record("fatal", False, repr(exc))

        failed = [item for item in self.results if not item.ok]
        total = len(self.results)
        passed = total - len(failed)
        print(f"\nSUMMARY pass={passed} fail={len(failed)} total={total}")
        return 1 if failed else 0


def main() -> int:
    parser = argparse.ArgumentParser(description="OpenClaw Fleet Web/API regression")
    parser.add_argument("--api-base", default="http://127.0.0.1:8765")
    parser.add_argument("--console-url", default="http://127.0.0.1:8510")
    parser.add_argument("--timeout", type=int, default=8)
    args = parser.parse_args()
    return FleetWebRegression(args.api_base, args.console_url, timeout=args.timeout).run()


if __name__ == "__main__":
    raise SystemExit(main())
