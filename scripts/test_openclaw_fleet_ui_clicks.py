#!/usr/bin/env python3
"""OpenClaw Fleet Console 真页面交互回归。

覆盖：
- 打开 Streamlit Console
- 切换导航：状态总览 / 聊天面板 / 基础设施
- 在聊天面板选择目标机器
- 发送一条真实消息
- 验证消息回显出现在页面中

依赖：Node.js + Playwright（沿用 scripts/ui_probe.py 的本机能力假设）
"""
from __future__ import annotations

import argparse
import json
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

JS = r'''
const { chromium } = require('playwright');

async function waitForText(page, text, timeout = 15000) {
  await page.waitForFunction(
    (needle) => document.body && document.body.innerText.includes(needle),
    text,
    { timeout }
  );
}

(async () => {
  const url = process.argv[2];
  const targetMachine = process.argv[3];
  const marker = process.argv[4];
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 1600, height: 1100 } });
  const steps = [];

  async function record(name, ok, detail) {
    steps.push({ name, ok, detail });
    console.log(JSON.stringify({ type: 'step', name, ok, detail }));
  }

  try {
    await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 30000 });
    await waitForText(page, 'OpenClaw 多机控制台', 30000);
    await record('open_console', true, page.url());

    await page.getByText('聊天面板', { exact: true }).click();
    await waitForText(page, '选择目标机器');
    await waitForText(page, '对话内容');
    await record('nav_chat', true, '聊天面板 loaded');

    const combo = page.locator('div[role="combobox"]').first();
    await combo.click({ timeout: 10000 });
    const option = page.getByText(targetMachine, { exact: true });
    await option.click({ timeout: 10000 });
    await waitForText(page, targetMachine);
    await record('select_machine', true, targetMachine);

    const chatInput = page.locator('textarea').first();
    await chatInput.click({ timeout: 10000 });
    await chatInput.fill(marker);
    await chatInput.press('Control+Enter').catch(() => null);
    const sendButton = page.getByRole('button', { name: /Send message/i }).first();
    if (await sendButton.isEnabled().catch(() => false)) {
      await sendButton.click({ timeout: 10000 });
    } else {
      await chatInput.press('Enter');
    }
    await waitForText(page, marker, 25000);
    await record('send_message', true, marker);

    await page.getByText('基础设施', { exact: true }).click();
    await waitForText(page, '选择基础设施机器');
    await waitForText(page, 'Colima 状态');
    await record('nav_infra', true, '基础设施 loaded');

    await page.getByText('状态总览', { exact: true }).click();
    await waitForText(page, '机器总数');
    await waitForText(page, '共享宿主 / 模拟冲突检查');
    await record('nav_status', true, '状态总览 loaded');

    console.log(JSON.stringify({ type: 'summary', ok: true, steps }));
    await browser.close();
    process.exit(0);
  } catch (err) {
    await record('fatal', false, String(err && err.stack ? err.stack : err));
    console.log(JSON.stringify({ type: 'summary', ok: false, steps }));
    await page.screenshot({ path: 'data/openclaw_fleet_ui_click_failure.png', fullPage: true }).catch(() => {});
    await browser.close();
    process.exit(1);
  }
})();
'''


def main() -> int:
    parser = argparse.ArgumentParser(description="OpenClaw Fleet Console UI click regression")
    parser.add_argument("--url", default="http://127.0.0.1:8510")
    parser.add_argument("--machine", default="A1 Test Machine")
    parser.add_argument("--marker", default="ui-click-regression-marker")
    args = parser.parse_args()

    probe = subprocess.run(
        ["node", "-e", "require.resolve('playwright')"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=20,
    )
    if probe.returncode != 0:
        print("UI_CLICK_REGRESSION_BLOCKED: missing Node.js module 'playwright'", file=sys.stderr)
        print("Install hint: npm install playwright", file=sys.stderr)
        return 2

    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False) as f:
        f.write(JS)
        js_path = Path(f.name)

    try:
        result = subprocess.run(
            ["node", str(js_path), args.url, args.machine, args.marker],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=120,
        )
        if result.stdout:
            print(result.stdout, end="")
        if result.stderr:
            print(result.stderr, end="", file=sys.stderr)
        return result.returncode
    finally:
        js_path.unlink(missing_ok=True)


if __name__ == "__main__":
    import sys
    raise SystemExit(main())
