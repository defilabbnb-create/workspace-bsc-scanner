from __future__ import annotations

import hashlib
import json
import os
import shlex
import subprocess
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Callable

CACHE_TTL_SECONDS = 5
DEFAULT_OMXL_BASE_URL = os.getenv("OMXL_BASE_URL", "http://127.0.0.1:8000/v1/models")
DEFAULT_OMXL_API_KEY = os.getenv("OMXL_API_KEY", "3317")
ACCEPTANCE_COMMAND = [
    "bash",
    "deployment/multi-agent-pinyin/scripts/zongkong_dispatch.sh",
    "accept",
]


class AlertSeverity(Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class AlertCategory(Enum):
    DOCKER = "docker"
    OMXL = "omxl"
    ACCEPTANCE = "acceptance"
    COLIMA = "colima"
    STORAGE = "storage"
    NETWORK = "network"


class AlertStatus(Enum):
    ACTIVE = "active"
    RESOLVED = "resolved"


@dataclass
class Alert:
    id: str
    severity: AlertSeverity
    category: AlertCategory
    status: AlertStatus
    message: str
    component: str
    timestamp: int
    resolved_at: int | None = None
    stack_trace: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "severity": self.severity.value,
            "category": self.category.value,
            "status": self.status.value,
            "message": self.message,
            "component": self.component,
            "timestamp": self.timestamp,
            "resolved_at": self.resolved_at,
            "stack_trace": self.stack_trace,
        }


# 全局告警存储：key=component_id, value=list[Alert]
_ALERT_REGISTRY: dict[str, list[Alert]] = {}

# 告警聚合缓存
_ALERT_AGGREGATE_CACHE: dict[str, tuple[float, dict[str, Any]]] = {}
_ALERT_AGGREGATE_TTL_SECONDS = 30


def _generate_alert_id(component: str, message: str) -> str:
    """生成唯一告警 ID"""
    msg_hash = hashlib.md5(message.encode()).hexdigest()[:8]
    return f"{component}_{msg_hash}_{int(time.time())}"


def _classify_error_message(message: str) -> tuple[AlertCategory, AlertSeverity]:
    """结构化错误分类
    
    分类规则：
    - CRITICAL: 401 unauthorized, 认证失败
    - HIGH: failed, error, denied, 500 internal
    - MEDIUM: timeout, connection refused
    - LOW: 其他警告
    
    组件优先级：omxl > acceptance > colima > docker > storage > network
    """
    message_lower = message.lower()
    
    # omxl 相关错误（最高优先级）
    if any(kw in message_lower for kw in ["omxl", "http", "401", "500"]):
        if any(kw in message_lower for kw in ["401", "unauthorized"]):
            return AlertCategory.OMXL, AlertSeverity.CRITICAL
        elif any(kw in message_lower for kw in ["500", "internal server error"]):
            return AlertCategory.OMXL, AlertSeverity.HIGH
        elif "timeout" in message_lower:
            return AlertCategory.OMXL, AlertSeverity.MEDIUM
    
    # Acceptance 相关错误
    if any(kw in message_lower for kw in ["acceptance", "zongkong"]):
        if any(kw in message_lower for kw in ["failed", "error", "denied"]):
            return AlertCategory.ACCEPTANCE, AlertSeverity.HIGH
    
    # Colima 相关错误
    if any(kw in message_lower for kw in ["colima", "vm", "qemu"]):
        if any(kw in message_lower for kw in ["failed", "error", "denied"]):
            return AlertCategory.COLIMA, AlertSeverity.HIGH
    
    # Docker 相关错误
    if any(kw in message_lower for kw in ["docker", "container", "image", "network", "volume"]):
        if any(kw in message_lower for kw in ["permission denied", "denied", "refused"]):
            return AlertCategory.DOCKER, AlertSeverity.HIGH
        elif any(kw in message_lower for kw in ["failed", "error"]):
            return AlertCategory.DOCKER, AlertSeverity.MEDIUM
    
    # Storage 相关错误
    if any(kw in message_lower for kw in ["storage", "disk", "space", "no space"]):
        return AlertCategory.STORAGE, AlertSeverity.HIGH
    
    # Network 相关错误
    if any(kw in message_lower for kw in ["network", "connection refused", "unreachable"]):
        return AlertCategory.NETWORK, AlertSeverity.MEDIUM
    
    # 默认分类
    if any(kw in message_lower for kw in ["failed", "error"]):
        return AlertCategory.DOCKER, AlertSeverity.MEDIUM
    
    return AlertCategory.DOCKER, AlertSeverity.LOW


def _create_alert_from_probe_result(result: dict[str, Any], component: str) -> list[Alert]:
    """从探针结果生成告警列表"""
    alerts = []
    
    if result.get("status") == "error":
        message = result.get("message", "")
        category, severity = _classify_error_message(message)
        
        # 提取堆栈信息
        stack_trace = result.get("data", {}).get("stderr") or result.get("data", {}).get("raw")
        
        alert = Alert(
            id=_generate_alert_id(component, message),
            severity=severity,
            category=category,
            status=AlertStatus.ACTIVE,
            message=message[:200],  # 截断长消息
            component=component,
            timestamp=int(time.time()),
            stack_trace=str(stack_trace) if stack_trace else None,
        )
        alerts.append(alert)
    
    return alerts


def _aggregate_alerts() -> dict[str, Any]:
    """聚合所有组件告警
    
    聚合策略：
    1. 收集所有活跃告警
    2. 按严重性分级统计
    3. 按组件分组统计
    4. 计算整体健康度（最高严重性决定）
    """
    now = int(time.time())
    
    # 收集所有告警
    all_alerts: list[Alert] = []
    
    for component, alert_list in _ALERT_REGISTRY.items():
        all_alerts.extend(alert_list)
    
    # 按严重性统计
    critical = [a for a in all_alerts if a.severity == AlertSeverity.CRITICAL]
    high = [a for a in all_alerts if a.severity == AlertSeverity.HIGH]
    medium = [a for a in all_alerts if a.severity == AlertSeverity.MEDIUM]
    low = [a for a in all_alerts if a.severity == AlertSeverity.LOW]
    
    # 按组件统计
    by_component: dict[str, int] = {}
    for alert in all_alerts:
        by_component[alert.component] = by_component.get(alert.component, 0) + 1
    
    # 计算整体健康度
    total = len(all_alerts)
    if total == 0:
        overall_severity = AlertSeverity.LOW
    elif len(critical) > 0:
        overall_severity = AlertSeverity.CRITICAL
    elif len(high) > 0:
        overall_severity = AlertSeverity.HIGH
    elif len(medium) > 0:
        overall_severity = AlertSeverity.MEDIUM
    else:
        overall_severity = AlertSeverity.LOW
    
    aggregate = {
        "alerts": [a.to_dict() for a in all_alerts],
        "summary": {
            "total": total,
            "by_severity": {
                "critical": len(critical),
                "high": len(high),
                "medium": len(medium),
                "low": len(low),
            },
            "by_component": by_component,
            "overall_severity": overall_severity.value,
        },
        "timestamp": now,
    }
    
    # 缓存聚合结果
    _ALERT_AGGREGATE_CACHE["aggregate"] = (now, aggregate)
    
    return aggregate


def _get_cached_alerts() -> dict[str, Any]:
    """获取缓存的告警聚合结果"""
    now = int(time.time())
    cached = _ALERT_AGGREGATE_CACHE.get("aggregate")
    
    if cached and now - cached[0] < _ALERT_AGGREGATE_TTL_SECONDS:
        return cached[1]
    
    # 缓存过期，重新聚合
    return _aggregate_alerts()


def _clear_alert_cache():
    """清除告警聚合缓存"""
    _ALERT_AGGREGATE_CACHE.clear()


def register_alert(alert: Alert):
    """注册单个告警"""
    if alert.component not in _ALERT_REGISTRY:
        _ALERT_REGISTRY[alert.component] = []
    _ALERT_REGISTRY[alert.component].append(alert)


def clear_alerts(component: str | None = None):
    """清除告警（可选按组件）"""
    if component:
        _ALERT_REGISTRY.pop(component, None)
    else:
        _ALERT_REGISTRY.clear()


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


def _now() -> int:
    return int(time.time())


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


def _safe_cached(key: str, builder: Callable[[], dict[str, Any]], ttl: int = CACHE_TTL_SECONDS) -> dict[str, Any]:
    """安全的缓存函数，即使 builder 失败也返回降级结果"""
    now = time.time()
    cached = _CACHE.get(key)
    if cached and now - cached[0] < ttl:
        return cached[1]
    
    try:
        value = builder()
        _CACHE[key] = (now, value)
        return value
    except Exception as exc:
        # 降级：返回错误状态但不中断调用链
        return {
            "status": "error",
            "message": f"cache builder failed: {exc}",
            "updated_at": _now(),
            "data": {"error": str(exc)},
        }


def _safe_probe(probe_func: Callable[[], dict[str, Any]], fallback_status: str = "error") -> dict[str, Any]:
    """安全的探针包装器，即使探针失败也返回降级结果
    
    目的：避免子探针失败导致整体健康检查不可用
    """
    try:
        result = probe_func()
        # 确保结果包含必要字段
        if not isinstance(result, dict):
            return {
                "status": fallback_status,
                "message": f"probe returned non-dict: {type(result)}",
                "updated_at": _now(),
                "data": {},
            }
        return result
    except Exception as exc:
        return {
            "status": fallback_status,
            "message": f"probe failed: {exc}",
            "updated_at": _now(),
            "data": {"error": str(exc)},
        }


def _probe_colima() -> dict[str, Any]:
    cmd = ["colima", "status"]
    ok, stdout, stderr = _run(cmd)
    
    # 注册告警（如果失败）
    if not ok:
        alert = Alert(
            id=_generate_alert_id("colima", hash(stderr)),
            severity=AlertSeverity.HIGH,
            category=AlertCategory.COLIMA,
            status=AlertStatus.ACTIVE,
            message=stdout or stderr or "colima status unavailable",
            component="colima",
            timestamp=int(time.time()),
            stack_trace=stderr,
        )
        register_alert(alert)
    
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
    
    if not ok:
        alert = Alert(
            id=_generate_alert_id("docker_context", hash(stderr)),
            severity=AlertSeverity.MEDIUM,
            category=AlertCategory.DOCKER,
            status=AlertStatus.ACTIVE,
            message=stdout or stderr or "docker context unavailable",
            component="docker_context",
            timestamp=int(time.time()),
            stack_trace=stderr,
        )
        register_alert(alert)
    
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
    
    if not ok:
        alert = Alert(
            id=_generate_alert_id("containers", hash(stderr)),
            severity=AlertSeverity.MEDIUM,
            category=AlertCategory.DOCKER,
            status=AlertStatus.ACTIVE,
            message=f"{len(containers)} containers" if ok else (stderr or "container listing failed"),
            component="containers",
            timestamp=int(time.time()),
            stack_trace=stderr,
        )
        register_alert(alert)
    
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
    
    if not ok:
        alert = Alert(
            id=_generate_alert_id("storage", hash(stderr)),
            severity=AlertSeverity.HIGH,
            category=AlertCategory.STORAGE,
            status=AlertStatus.ACTIVE,
            message="storage summary ready" if ok else (stderr or "storage summary unavailable"),
            component="storage",
            timestamp=int(time.time()),
            stack_trace=stderr,
        )
        register_alert(alert)
    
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
    
    if not ok:
        alert = Alert(
            id=_generate_alert_id("network", hash(stderr)),
            severity=AlertSeverity.MEDIUM,
            category=AlertCategory.NETWORK,
            status=AlertStatus.ACTIVE,
            message=f"{len(items)} networks" if ok else (stderr or "network listing unavailable"),
            component="network",
            timestamp=int(time.time()),
            stack_trace=stderr,
        )
        register_alert(alert)
    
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
        
        # 根据 HTTP 状态码分类告警
        if exc.code == 401:
            severity = AlertSeverity.CRITICAL
        elif exc.code >= 500:
            severity = AlertSeverity.HIGH
        else:
            severity = AlertSeverity.MEDIUM
        
        alert = Alert(
            id=_generate_alert_id("omxl", hash(body)),
            severity=severity,
            category=AlertCategory.OMXL,
            status=AlertStatus.ACTIVE,
            message=f"omxl http {exc.code}",
            component="omxl",
            timestamp=int(time.time()),
            stack_trace=body,
        )
        register_alert(alert)
        
        return ProbeResult(
            status="error",
            message=f"omxl http {exc.code}",
            updated_at=_now(),
            command=f"GET {DEFAULT_OMXL_BASE_URL}",
            data={"base_url": DEFAULT_OMXL_BASE_URL, "error": body},
        ).to_dict()
    except Exception as exc:
        alert = Alert(
            id=_generate_alert_id("omxl", hash(str(exc))),
            severity=AlertSeverity.HIGH,
            category=AlertCategory.OMXL,
            status=AlertStatus.ACTIVE,
            message=str(exc),
            component="omxl",
            timestamp=int(time.time()),
            stack_trace=str(exc),
        )
        register_alert(alert)
        
        return ProbeResult(
            status="error",
            message=str(exc),
            updated_at=_now(),
            command=f"GET {DEFAULT_OMXL_BASE_URL}",
            data={"base_url": DEFAULT_OMXL_BASE_URL},
        ).to_dict()


def _probe_acceptance() -> dict[str, Any]:
    ok, stdout, stderr = _run(ACCEPTANCE_COMMAND, timeout=120)
    
    if not ok:
        alert = Alert(
            id=_generate_alert_id("acceptance", hash(stderr)),
            severity=AlertSeverity.HIGH,
            category=AlertCategory.ACCEPTANCE,
            status=AlertStatus.ACTIVE,
            message="acceptance passed" if ok else "acceptance failed",
            component="acceptance",
            timestamp=int(time.time()),
            stack_trace=stderr,
        )
        register_alert(alert)
    
    return ProbeResult(
        status="healthy" if ok else "error",
        message="acceptance passed" if ok else "acceptance failed",
        updated_at=_now(),
        command=shlex.join(ACCEPTANCE_COMMAND),
        data={"stdout": stdout, "stderr": stderr},
    ).to_dict()


def get_overview_status() -> dict[str, Any]:
    """获取聚合状态，使用安全包装器避免子探针失败导致整体不可用"""
    
    def _build_overview() -> dict[str, Any]:
        return {
            "status": "healthy",
            "message": "overview aggregated",
            "updated_at": _now(),
            "data": {
                "colima": _safe_probe(_probe_colima, "warning"),
                "docker_context": _safe_probe(_probe_docker_context, "warning"),
                "containers": _safe_probe(_probe_containers, "warning"),
                "omxl": _safe_probe(_probe_omxl, "warning"),
                "acceptance": _safe_probe(_probe_acceptance, "warning"),
            },
        }
    
    result = _safe_cached("overview", _build_overview)
    
    # 聚合告警并添加到结果中
    result["alerts"] = _get_cached_alerts()
    
    return result


def get_containers_status() -> dict[str, Any]:
    return _safe_cached("containers", _probe_containers)


def get_storage_status() -> dict[str, Any]:
    return _safe_cached("storage", _probe_storage)


def get_network_status() -> dict[str, Any]:
    return _safe_cached("network", _probe_network)


def get_health_status() -> dict[str, Any]:
    """获取健康状态，使用安全包装器避免子探针失败导致整体不可用"""
    
    def _build_health() -> dict[str, Any]:
        return {
            "status": "healthy",
            "message": "health aggregated",
            "updated_at": _now(),
            "data": {
                "colima": _safe_probe(_probe_colima, "warning"),
                "docker_context": _safe_probe(_probe_docker_context, "warning"),
                "omxl": _safe_probe(_probe_omxl, "warning"),
                "acceptance": _safe_probe(_probe_acceptance, "warning"),
            },
        }
    
    result = _safe_cached("health", _build_health)
    
    # 聚合告警并添加到结果中
    result["alerts"] = _get_cached_alerts()
    
    return result


def get_logs(name: str, tail: int = 120) -> dict[str, Any]:
    cmd = ["docker", "logs", f"--tail={max(1, min(tail, 500))}", name]
    ok, stdout, stderr = _run(cmd, timeout=12)
    
    if not ok:
        alert = Alert(
            id=_generate_alert_id(f"logs_{name}", hash(stderr)),
            severity=AlertSeverity.MEDIUM,
            category=AlertCategory.DOCKER,
            status=AlertStatus.ACTIVE,
            message=f"logs for {name} unavailable",
            component=f"logs_{name}",
            timestamp=int(time.time()),
            stack_trace=stderr,
        )
        register_alert(alert)
    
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
