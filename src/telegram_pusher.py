"""Telegram 推送兼容层 - 保持主链可选告警接口稳定"""
from __future__ import annotations

import importlib.util
import logging
from pathlib import Path
from typing import Any

log = logging.getLogger(__name__)

_LEGACY_PATH = Path(__file__).resolve().parents[1] / "legacy" / "experimental_alerts" / "telegram_pusher.py"


class _NoopTelegramPusher:
    """安全降级的 Telegram 推送器。"""

    def __init__(self, target: str = "David", dry_run: bool = False):
        self.target = target
        self.dry_run = dry_run
        self.stats = {"sent": 0, "failed": 0, "disabled": 1}

    def push(self, report: dict[str, Any]) -> bool:
        log.info("Telegram 推送已降级为 no-op: %s", report.get("address", "?"))
        return False

    def get_stats(self) -> dict[str, int]:
        return dict(self.stats)


def _load_legacy_class() -> type | None:
    if not _LEGACY_PATH.exists():
        return None

    try:
        spec = importlib.util.spec_from_file_location("legacy_telegram_pusher", _LEGACY_PATH)
        if spec is None or spec.loader is None:
            return None
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return getattr(module, "TelegramPusher", None)
    except Exception as exc:
        log.warning("加载 legacy TelegramPusher 失败: %s", exc)
        return None


_LegacyTelegramPusher = _load_legacy_class()


class TelegramPusher(_LegacyTelegramPusher or _NoopTelegramPusher):
    """兼容旧导入路径；优先复用 legacy 实现，不可用时安全降级。"""

    pass
