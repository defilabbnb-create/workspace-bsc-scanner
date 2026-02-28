#!/usr/bin/env python3
"""子任务监工 - 每3分钟检查一次本地模型任务状态"""
import subprocess
import json
import time
import sys
from datetime import datetime

CHECK_INTERVAL = 180  # 3分钟
SLOW_THRESHOLD = 300  # 5分钟算慢
STUCK_THRESHOLD = 600  # 10分钟算卡住

def log(msg):
    ts = datetime.now().strftime("%H:%M:%S")
    print(f"[{ts}] {msg}")

def check_subagents():
    """调用 openclaw 检查子任务状态"""
    # 通过 sessions_list 获取活跃子任务
    try:
        result = subprocess.run(
            ["openclaw", "sessions", "list", "--kinds", "subagent", "--active-minutes", "60", "--message-limit", "0"],
            capture_output=True, text=True, timeout=10
        )
        if result.returncode != 0:
            log(f"⚠️ 查询失败: {result.stderr[:100]}")
            return
        
        data = json.loads(result.stdout) if result.stdout.strip() else {}
        sessions = data.get("sessions", [])
        
        active = [s for s in sessions if s.get("status") == "running"]
        
        if not active:
            log("✅ 无活跃任务")
            return
        
        for s in active:
            label = s.get("label", "unknown")
            runtime_ms = s.get("runtimeMs", 0)
            runtime_min = runtime_ms / 60000
            
            if runtime_ms > STUCK_THRESHOLD * 1000:
                log(f"🚨 {label}: {runtime_min:.1f}分钟，可能卡住了！需要人工干预")
            elif runtime_ms > SLOW_THRESHOLD * 1000:
                log(f"⚠️ {label}: {runtime_min:.1f}分钟，有点慢")
            else:
                log(f"🔄 {label}: {runtime_min:.1f}分钟，正常")
    
    except subprocess.TimeoutExpired:
        log("⚠️ openclaw 命令超时")
    except json.JSONDecodeError:
        log("⚠️ 解析输出失败")
    except FileNotFoundError:
        log("⚠️ openclaw 命令不存在，改用简单模式")
        check_simple()

def check_simple():
    """简单模式：检查 vLLM 是否在响应"""
    try:
        result = subprocess.run(
            ["curl", "-s", "--noproxy", "*", "-o", "/dev/null", "-w", "%{http_code}",
             "http://127.0.0.1:1234/v1/models"],
            capture_output=True, text=True, timeout=5
        )
        code = result.stdout.strip()
        if code == "200":
            log("🟢 vLLM 在线")
        else:
            log(f"🔴 vLLM 异常: HTTP {code}")
    except Exception as e:
        log(f"🔴 vLLM 不可达: {e}")

if __name__ == "__main__":
    log("🔍 监工启动，每3分钟检查一次")
    log(f"   慢任务阈值: {SLOW_THRESHOLD//60}分钟")
    log(f"   卡住阈值: {STUCK_THRESHOLD//60}分钟")
    
    try:
        while True:
            check_subagents()
            time.sleep(CHECK_INTERVAL)
    except KeyboardInterrupt:
        log("监工下班")
