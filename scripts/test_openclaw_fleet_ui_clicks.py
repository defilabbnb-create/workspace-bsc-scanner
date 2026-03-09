#!/usr/bin/env python3
"""OpenClaw Fleet Console 真页面交互回归。

覆盖：
- 打开 Streamlit Console
- 切换导航：状态总览 / 聊天面板 / 基础设施
- 在聊天面板选择目标机器
- 发送一条真实消息
- 验证消息回显出现在页面中

依赖：Node.js + Playwright。
优先使用本地 `playwright` 模块；若缺失，则自动回退到 `npx -y -p playwright node ...`。
"""
from __future__ import annotations

import argparse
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

async function clickSidebarLabel(page, label) {
  const radioMap = {
    '聊天面板': 1,
    '机器资产': 2,
    '基础设施': 3,
    '状态总览': 0,
  };
  if (label in radioMap) {
    const radio = page.locator('input[type="radio"]').nth(radioMap[label]);
    if (await radio.count().catch(() => 0)) {
      await radio.evaluate((el) => {
        el.click();
        el.dispatchEvent(new Event('change', { bubbles: true }));
      }).catch(() => null);
      await page.waitForTimeout(1200);
      const bodyText = (await page.locator('body').textContent().catch(() => '')) || '';
      if (label === '聊天面板' && bodyText.includes('选择目标机器')) return;
      if (label === '基础设施' && bodyText.includes('选择基础设施机器')) return;
      if (label === '状态总览' && bodyText.includes('机器总数')) return;
      if (label === '机器资产' && bodyText.includes('机器资产')) return;
    }
  }

  const candidates = [
    page.locator('[data-testid="stSidebar"] p').filter({ hasText: label }).first(),
    page.locator('[data-testid="stSidebar"] label').filter({ hasText: label }).first(),
    page.getByText(label, { exact: true }).first(),
  ];
  for (const target of candidates) {
    if (await target.count().catch(() => 0)) {
      await target.click({ timeout: 10000, force: true }).catch(() => null);
      await page.waitForTimeout(1000);
      const bodyText = (await page.locator('body').textContent().catch(() => '')) || '';
      if (label === '聊天面板' && bodyText.includes('选择目标机器')) return;
      if (label === '基础设施' && bodyText.includes('选择基础设施机器')) return;
      if (label === '状态总览' && bodyText.includes('机器总数')) return;
      if (label === '机器资产' && bodyText.includes('机器资产')) return;
    }
  }
  throw new Error(`sidebar label click failed: ${label}`);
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

    await clickSidebarLabel(page, '聊天面板');
    await waitForText(page, '选择目标机器', 20000);
    await waitForText(page, '对话内容', 20000);
    await record('nav_chat', true, '聊天面板 loaded');

    const combo = page.locator('div[role="combobox"]').first();
    await combo.click({ timeout: 10000, force: true });
    const option = page.getByText(targetMachine, { exact: true }).last();
    await option.click({ timeout: 10000, force: true });
    await waitForText(page, targetMachine, 15000);
    await record('select_machine', true, targetMachine);

    const chatInput = page.locator('textarea').first();
    await chatInput.click({ timeout: 10000, force: true });
    await chatInput.fill(marker);
    const sendButton = page.getByRole('button', { name: /Send message/i }).first();
    if (await sendButton.isEnabled().catch(() => false)) {
      await sendButton.click({ timeout: 10000, force: true });
    } else {
      await chatInput.press('Enter');
    }
    await waitForText(page, marker, 25000);
    await record('send_message', true, marker);

    await clickSidebarLabel(page, '基础设施');
    await waitForText(page, '选择基础设施机器', 20000);
    await waitForText(page, 'Colima 状态', 20000);
    await record('nav_infra', true, '基础设施 loaded');

    await clickSidebarLabel(page, '状态总览');
    await waitForText(page, '机器总数', 20000);
    await waitForText(page, '共享宿主 / 模拟冲突检查', 20000);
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


def has_local_playwright() -> bool:
    probe = subprocess.run(
        ["node", "-e", "require.resolve('playwright')"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=20,
    )
    return probe.returncode == 0


def has_npx_playwright() -> bool:
    probe = subprocess.run(
        ["npx", "--yes", "playwright", "--version"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=60,
    )
    return probe.returncode == 0


def main() -> int:
    parser = argparse.ArgumentParser(description="OpenClaw Fleet Console UI click regression")
    parser.add_argument("--url", default="http://127.0.0.1:8510")
    parser.add_argument("--machine", default="A1 Test Machine")
    parser.add_argument("--marker", default="ui-click-regression-marker")
    args = parser.parse_args()

    if has_local_playwright():
        runner = ["node"]
    elif has_npx_playwright():
        runner = ["npx", "-y", "-p", "playwright", "node"]
    else:
        print("UI_CLICK_REGRESSION_BLOCKED: missing playwright runtime", file=sys.stderr)
        print("Install hint: npm install playwright  或确认 npx playwright 可用", file=sys.stderr)
        return 2

    tmp_dir = ROOT / "data" / "tmp"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, dir=tmp_dir) as f:
        f.write(JS)
        js_path = Path(f.name)

    try:
        result = subprocess.run(
            [*runner, str(js_path), args.url, args.machine, args.marker],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=180,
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
