"""地址标签查询"""
import json
from pathlib import Path


class AddressLabeler:
    def __init__(self, path: str | None = None):
        p = Path(path) if path else Path(__file__).parent.parent / "data" / "known_addresses.json"
        if p.exists():
            self._labels: dict[str, dict] = {k.lower(): v for k, v in json.loads(p.read_text()).items()}
        else:
            self._labels = {}

    def lookup(self, address: str) -> dict | None:
        """返回标签信息或 None"""
        return self._labels.get(address.strip().lower())

    def is_safe(self, address: str) -> bool:
        """是否已知安全地址"""
        info = self.lookup(address)
        return info is not None and info.get("risk") == "safe"

    def all_labels(self) -> dict[str, dict]:
        """返回全部标签"""
        return dict(self._labels)
