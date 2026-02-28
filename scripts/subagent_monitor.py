#!/usr/bin/env python3
"""
本地模型子任务智能监控器
- 定期检查子任务状态
- 检测复读/卡死/错误
- 自动告警 + 记录日志
"""
import json
import time
import subprocess
import re
from datetime import datetime
from pathlib import Path

LOG_DIR = Path("/Users/v188/workspace-bsc-scanner/memory")
LOG_FILE = LOG_DIR / "subagent-monitor.log"

# 监控配置
CHECK_INTERVAL = 60        # 每60秒检查一次
STALL_THRESHOLD = 300      # 5分钟无新输出视为卡死
REPETITION_THRESHOLD = 3   # 连续3次相同输出视为复读
MAX_RUNTIME = 600          # 10分钟超时

class SubagentMonitor:
    def __init__(self):
        self.tasks = {}  # label -> {start_time, last_output, last_change, repeat_count, status}
    
    def log(self, msg):
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        line = f"[{ts}] {msg}"
        print(line)
        with open(LOG_FILE, "a") as f:
            f.write(line + "\n")
    
    def register_task(self, label, session_key):
        self.tasks[label] = {
            "session_key": session_key,
            "start_time": time.time(),
            "last_output": "",
            "last_change": time.time(),
            "repeat_count": 0,
            "status": "running"
        }
        self.log(f"📋 注册任务: {label} (session: {session_key})")
    
    def check_repetition(self, label, output):
        """检测复读"""
        task = self.tasks[label]
        if not output:
            return False
        
        # 取最后200字符比较
        tail = output[-200:].strip()
        if tail == task["last_output"]:
            task["repeat_count"] += 1
        else:
            task["repeat_count"] = 0
            task["last_output"] = tail
            task["last_change"] = time.time()
        
        return task["repeat_count"] >= REPETITION_THRESHOLD
    
    def check_stall(self, label):
        """检测卡死"""
        task = self.tasks[label]
        return (time.time() - task["last_change"]) > STALL_THRESHOLD
    
    def check_timeout(self, label):
        """检测超时"""
        task = self.tasks[label]
        return (time.time() - task["start_time"]) > MAX_RUNTIME
    
    def get_status_summary(self):
        """生成状态摘要"""
        summary = []
        for label, task in self.tasks.items():
            elapsed = int(time.time() - task["start_time"])
            status = task["status"]
            summary.append(f"  {label}: {status} ({elapsed}s)")
        return "\n".join(summary)
    
    def check_all(self):
        """检查所有任务"""
        alerts = []
        for label, task in self.tasks.items():
            if task["status"] != "running":
                continue
            
            # 检测复读
            if task["repeat_count"] >= REPETITION_THRESHOLD:
                task["status"] = "repetition_loop"
                alerts.append(f"🔴 {label}: 复读循环！连续 {task['repeat_count']} 次相同输出")
            
            # 检测卡死
            elif self.check_stall(label):
                task["status"] = "stalled"
                stall_time = int(time.time() - task["last_change"])
                alerts.append(f"🟡 {label}: 卡死 {stall_time}s 无新输出")
            
            # 检测超时
            elif self.check_timeout(label):
                task["status"] = "timeout"
                alerts.append(f"🟠 {label}: 超时 {MAX_RUNTIME}s")
        
        return alerts


def format_alert_message(alerts, summary):
    """格式化告警消息"""
    if not alerts:
        return None
    msg = "⚠️ 子任务监控告警:\n"
    msg += "\n".join(alerts)
    msg += f"\n\n当前状态:\n{summary}"
    return msg


if __name__ == "__main__":
    monitor = SubagentMonitor()
    monitor.log("🚀 子任务监控器启动")
    print("用法: 通过 OpenClaw cron 或直接 import 使用")
    print(f"日志: {LOG_FILE}")
