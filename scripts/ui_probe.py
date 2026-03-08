#!/usr/bin/env python3
"""自动化 UI 探测器：定期检查 Streamlit 页面异常并截图/抓取 traceback。"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTBOX = ROOT / "data" / "cloud_fix_outbox"
TARGET = os.getenv("UI_PROBE_URL", "http://127.0.0.1:8502")

JS = r'''
const { chromium } = require('playwright');
(async () => {
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 1440, height: 960 } });
  await page.goto(process.argv[2], { waitUntil: 'networkidle', timeout: 30000 }).catch(() => {});
  await page.screenshot({ path: process.argv[3], fullPage: true });
  const body = await page.textContent('body').catch(() => '');
  const errorText = body || '';
  const hasException = /Streamlit Exception|Connection Error|Traceback|Exception/i.test(errorText);
  console.log(JSON.stringify({ hasException, errorText: errorText.slice(0, 20000) }));
  await browser.close();
})();
'''


def run_probe(url: str) -> tuple[bool, dict, Path]:
    OUTBOX.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    screenshot = OUTBOX / f"ui-probe-{ts}.png"

    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False) as js:
        js.write(JS)
        js_path = js.name

    try:
        result = subprocess.run(
            ["node", js_path, url, str(screenshot)],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=60,
        )
        payload = json.loads((result.stdout or "{}").strip() or "{}")
        return bool(payload.get("hasException")), payload, screenshot
    finally:
        Path(js_path).unlink(missing_ok=True)


def persist_exception(url: str, payload: dict, screenshot: Path) -> Path:
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    record = {
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "kind": "ui_probe_exception",
        "url": url,
        "screenshot": str(screenshot.relative_to(ROOT)),
        "traceback": payload.get("errorText", ""),
    }
    out = OUTBOX / f"ui-probe-{ts}.json"
    out.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
    return out


def probe_once(url: str) -> bool:
    has_exception, payload, screenshot = run_probe(url)
    if has_exception:
        persist_exception(url, payload, screenshot)
        print("UI_PROBE_EXCEPTION=1")
        return False
    if screenshot.exists():
        screenshot.unlink()
    print("UI_PROBE_OK")
    return True


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default=TARGET)
    parser.add_argument("--loop", action="store_true", help="持续探测，每 interval 秒执行一次")
    parser.add_argument("--interval", type=int, default=300, help="循环模式探测间隔秒数")
    args = parser.parse_args()

    if args.loop:
        while True:
            probe_once(args.url)
            time.sleep(max(30, args.interval))
    return 0 if probe_once(args.url) else 1


if __name__ == "__main__":
    raise SystemExit(main())
