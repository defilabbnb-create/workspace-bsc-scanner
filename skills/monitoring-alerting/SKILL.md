---
name: monitoring-alerting
description: "监控告警：实时监控系统健康状态，自动告警。适用于任何需要监控的生产系统。"
---

# 监控告警 (Monitoring & Alerting)

实时监控系统健康状态，及时发现和处理问题。

## 何时触发
- 系统上线后持续监控
- 性能异常、错误率上升
- 资源使用超限
- 用户说"监控"、"告警"、"健康检查"

---

## 一、可直接执行的脚本
- `scripts/check_health.py`：检查 `data/scanner.db` 是否存在、大小与当前表清单
- `scripts/run_poa_smoke.py`：从项目根目录运行 `test_e2e_simplified.py` 做 PoA 冒烟验证
- 用法：
  - `python3 skills/monitoring-alerting/scripts/check_health.py`
  - `python3 skills/monitoring-alerting/scripts/run_poa_smoke.py`

---

## 二、健康检查端点

### Flask/FastAPI 实现
```python
# src/health_check.py
from flask import Flask, jsonify
import psutil
import time
from pathlib import Path

app = Flask(__name__)

@app.route('/health')
def health():
    """基础健康检查"""
    return jsonify({
        "status": "healthy",
        "timestamp": int(time.time())
    })

@app.route('/health/detailed')
def health_detailed():
    """详细健康检查"""
    db_path = Path("data/scanner.db")
    
    checks = {
        "database": {
            "exists": db_path.exists(),
            "size_mb": db_path.stat().st_size / (1024*1024) if db_path.exists() else 0
        },
        "memory": {
            "used_percent": psutil.virtual_memory().percent,
            "available_mb": psutil.virtual_memory().available / (1024*1024)
        },
        "cpu": {
            "percent": psutil.cpu_percent(interval=1)
        },
        "disk": {
            "used_percent": psutil.disk_usage('/').percent
        }
    }
    
    # 判断整体状态
    status = "healthy"
    if checks["memory"]["used_percent"] > 90:
        status = "warning"
    if checks["disk"]["used_percent"] > 95:
        status = "critical"
    
    return jsonify({
        "status": status,
        "checks": checks,
        "timestamp": int(time.time())
    })

@app.route('/metrics')
def metrics():
    """Prometheus 格式指标"""
    from src.database import Database
    db = Database()
    
    # 获取统计数据
    stats = db.execute("""
        SELECT 
            COUNT(*) as total_contracts,
            SUM(CASE WHEN risk_level='HIGH' THEN 1 ELSE 0 END) as high_risk,
            AVG(scan_duration) as avg_scan_time
        FROM contracts
        WHERE created_at > datetime('now', '-24 hours')
    """).fetchone()
    
    metrics = f"""
# HELP scanner_contracts_total Total contracts scanned
# TYPE scanner_contracts_total counter
scanner_contracts_total {stats[0]}

# HELP scanner_high_risk_total High risk contracts found
# TYPE scanner_high_risk_total counter
scanner_high_risk_total {stats[1]}

# HELP scanner_scan_duration_seconds Average scan duration
# TYPE scanner_scan_duration_seconds gauge
scanner_scan_duration_seconds {stats[2] or 0}

# HELP system_memory_percent Memory usage percent
# TYPE system_memory_percent gauge
system_memory_percent {psutil.virtual_memory().percent}

# HELP system_cpu_percent CPU usage percent
# TYPE system_cpu_percent gauge
system_cpu_percent {psutil.cpu_percent()}
"""
    
    db.close()
    return metrics, 200, {'Content-Type': 'text/plain'}

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080)
```

---

## 二、RPC 节点监控

### RPC 健康检查
```python
# src/rpc_monitor.py
import asyncio
import aiohttp
import time
from typing import Dict, List

class RPCMonitor:
    """RPC 节点监控"""
    
    def __init__(self, rpc_urls: List[str]):
        self.rpc_urls = rpc_urls
        self.stats = {}
    
    async def check_rpc(self, url: str) -> Dict:
        """检查单个 RPC"""
        start = time.time()
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    url,
                    json={"jsonrpc": "2.0", "method": "eth_blockNumber", "params": [], "id": 1},
                    timeout=aiohttp.ClientTimeout(total=5)
                ) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        latency = (time.time() - start) * 1000
                        
                        return {
                            "url": url,
                            "status": "healthy",
                            "latency_ms": round(latency, 2),
                            "block_number": int(data.get("result", "0x0"), 16)
                        }
                    else:
                        return {
                            "url": url,
                            "status": "error",
                            "error": f"HTTP {resp.status}"
                        }
        except Exception as e:
            return {
                "url": url,
                "status": "error",
                "error": str(e)
            }
    
    async def check_all(self) -> List[Dict]:
        """检查所有 RPC"""
        tasks = [self.check_rpc(url) for url in self.rpc_urls]
        results = await asyncio.gather(*tasks)
        
        # 更新统计
        for result in results:
            url = result["url"]
            if url not in self.stats:
                self.stats[url] = {"total": 0, "failures": 0}
            
            self.stats[url]["total"] += 1
            if result["status"] != "healthy":
                self.stats[url]["failures"] += 1
        
        return results
    
    def get_best_rpc(self) -> str:
        """获取最佳 RPC"""
        best = None
        best_score = float('inf')
        
        for url, stats in self.stats.items():
            if stats["total"] == 0:
                continue
            
            failure_rate = stats["failures"] / stats["total"]
            if failure_rate < best_score:
                best_score = failure_rate
                best = url
        
        return best or self.rpc_urls[0]

# 使用示例
async def main():
    monitor = RPCMonitor([
        "https://bsc-dataseed.binance.org/",
        "https://bsc.publicnode.com",
        "https://bsc-dataseed2.binance.org/"
    ])
    
    results = await monitor.check_all()
    for r in results:
        print(f"{r['url']}: {r['status']} ({r.get('latency_ms', 'N/A')}ms)")
    
    print(f"\n最佳 RPC: {monitor.get_best_rpc()}")

if __name__ == "__main__":
    asyncio.run(main())
```

---

## 三、系统资源监控

### 资源监控脚本
```python
# scripts/monitor_resources.py
import psutil
import time
import logging
from pathlib import Path

logging.basicConfig(level=logging.INFO)
log = logging.getLogger(__name__)

class ResourceMonitor:
    """系统资源监控"""
    
    def __init__(self):
        self.thresholds = {
            "memory_percent": 85,
            "cpu_percent": 80,
            "disk_percent": 90
        }
    
    def check_memory(self) -> Dict:
        """检查内存"""
        mem = psutil.virtual_memory()
        return {
            "used_percent": mem.percent,
            "available_mb": mem.available / (1024 * 1024),
            "status": "warning" if mem.percent > self.thresholds["memory_percent"] else "ok"
        }
    
    def check_cpu(self) -> Dict:
        """检查 CPU"""
        cpu_percent = psutil.cpu_percent(interval=1)
        return {
            "percent": cpu_percent,
            "count": psutil.cpu_count(),
            "status": "warning" if cpu_percent > self.thresholds["cpu_percent"] else "ok"
        }
    
    def check_disk(self) -> Dict:
        """检查磁盘"""
        disk = psutil.disk_usage('/')
        return {
            "used_percent": disk.percent,
            "free_gb": disk.free / (1024 ** 3),
            "status": "warning" if disk.percent > self.thresholds["disk_percent"] else "ok"
        }
    
    def check_database(self, db_path: str) -> Dict:
        """检查数据库"""
        path = Path(db_path)
        if not path.exists():
            return {"status": "error", "error": "Database not found"}
        
        size_mb = path.stat().st_size / (1024 * 1024)
        return {
            "size_mb": round(size_mb, 2),
            "status": "warning" if size_mb > 2000 else "ok"
        }
    
    def check_all(self, db_path: str = "data/scanner.db") -> Dict:
        """检查所有资源"""
        return {
            "memory": self.check_memory(),
            "cpu": self.check_cpu(),
            "disk": self.check_disk(),
            "database": self.check_database(db_path),
            "timestamp": int(time.time())
        }
    
    def log_status(self, db_path: str = "data/scanner.db"):
        """记录状态"""
        status = self.check_all(db_path)
        
        # 检查是否有警告
        warnings = []
        for component, data in status.items():
            if isinstance(data, dict) and data.get("status") == "warning":
                warnings.append(component)
        
        if warnings:
            log.warning(f"⚠️  资源警告: {', '.join(warnings)}")
            for w in warnings:
                log.warning(f"  {w}: {status[w]}")
        else:
            log.info("✅ 所有资源正常")
        
        return status

# 使用示例
if __name__ == "__main__":
    monitor = ResourceMonitor()
    
    while True:
        monitor.log_status()
        time.sleep(60)  # 每分钟检查一次
```

---

## 四、告警通知

### Telegram 告警
```python
# src/alerting.py
import requests
import os
from typing import Dict, Optional

class AlertManager:
    """告警管理器"""
    
    def __init__(self):
        self.telegram_token = os.environ.get("TG_BOT_TOKEN")
        self.telegram_chat_id = os.environ.get("TG_CHAT_ID")
        self.alert_cooldown = {}  # 防止重复告警
    
    def should_alert(self, alert_key: str,_seconds: int = 300) -> bool:
        """检查是否应该发送告警（防止重复）"""
        import time
        now = time.time()
        
        if alert_key in self.alert_cooldown:
            last_alert = self.alert_cooldown[alert_key]
            if now - last_alert < cooldown_seconds:
                return False
        
        self.alert_cooldown[alert_key] = now
        return True
    
    def send_telegram(self, message: str, level: str = "warning"):
        """发送 Telegram 告警"""
        if not self.telegram_token or not self.telegram_chat_id:
            return False
        
        # 添加 emoji
        emoji = {
            "critical": "🔴",
            "warning": "⚠️",
            "info": "ℹ️"
        }.get(level, "📢")
        
        url = f"https://api.telegram.org/bot{self.telegram_token}/sendMessage"
        try:
            resp = requests.post(url, json={
                "chat_id": self.telegram_chat_id,
                "text": f"{emoji} {message}",
                "parse_mode": "Markdown"
            }, timeout=10)
            return resp.status_code == 200
        except Exception as e:
            print(f"Telegram 告警失败: {e}")
            return False
    
    def alert_high_memory(self, percent: float):
        """内存告警"""
        alert_key = "high_memory"
        if not self.should_alert(alert_key):
            return
        
        message = f"*内存使用率过高*\n当前: {percent:.1f}%\n建议: 检查内存泄漏或重启服务"
        self.send_telegram(message, "warning")
    
    def alert_high_cpu(self, percent: float):
        """CPU 告警"""
        alert_key = "high_cpu"
        if not self.should_alert(alert_key):
            return
        
        message = f"*CPU 使用率过高*\n当前: {percent:.1f}%\n建议: 检查是否有死循环或优化算法"
        self.send_telegram(message, "warning")
    
    def alert_disk_full(self, percent: float, free_gb: float):
        """磁盘告警"""
        alert_key = "disk_full"
        if not self.should_alert(alert_key, cooldown_seconds=600):  # 10分钟冷却
            return
        
        message = f"*磁盘空间不足*\n使用率: {percent:.1f}%\n剩余: {free_gb:.2f} GB\n建议: 清理日志或扩容"
        self.send_telegram(message, "critical")
    
    def alert_rpc_failure(self, url: str, error: str):
        """RPC 失败告警"""
        alert_key = f"rpc_failure_{url}"
        if not self.should_alert(alert_key):
            return
        
        message = f"*RPC 节点故障*\nURL: `{url}`\n错误: {error}\n建议: 切换到备用 RPC"
        self.send_telegram(message, "warning")
    
    def alert_scan_failure(self, address: str, error: str):
        """扫描失败告警"""
        alert_key = f"scan_failure_{address}"
        if not self.should_alert(alert_key, cooldown_seconds=60):
            return
        
        message = f"*合约扫描失败*\n地址: `{address}`\n错误: {error}"
        self.send_telegram(message, "info")

# 使用示例
if __name__ == "__main__":
    alerter = AlertManager()
    
    # 测试告警
    alerter.alert_high_memory(92.5)
    alerter.alert_disk_full(95.2, 5.3)
```

---

## 五、日志监控

### 日志分析脚本
```python
# scripts/analyze_logs.py
import re
from pathlib import Path
from collections import Counter
from datetime import datetime, timedelta

class LogAnalyzer:
    """日志分析器"""
    
    def __init__(self, log_file: str):
        self.log_file = Path(log_file)
    
    def parse_log_line(self, line: str) -> dict:
        """解析日志行"""
        # 2026-03-07 12:00:00 - ERROR - src.scanner:scanner.py:42 - Error message
        pattern = r'(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}) - (\w+) - (.+?) - (.+)'
        match = re.match(pattern, line)
        
        if match:
            return {
                "timestamp": match.group(1),
                "level": match.group(2),
                "location": match.group(3),
                "message": match.group(4)
            }
        return None
    
    def analyze_errors(self, hours: int = 24) -> dict:
        """分析错误日志"""
        if not self.log_file.exists():
            return {"error": "Log file not found"}
        
        cutoff = datetime.now() - timedelta(hours=hours)
        errors = []
        warnings = []
        
        with open(self.log_file) as f:
            for line in f:
                parsed = self.parse_log_line(line)
                if not parsed:
                    continue
                
                log_time = datetime.strptime(parsed["timestamp"], "%Y-%m-%d %H:%M:%S")
                if log_time < cutoff:
                    continue
                
                if parsed["level"] == "ERROR":
                    errors.append(parsed)
                elif parsed["level"] == "WARNING":
                    warnings.append(parsed)
        
        # 统计错误类型
        error_types = Counter([e["message"].split(":")[0] for e in errors])
        
        return {
            "total_errors": len(errors),
            "total_warnings": len(warnings),
            "error_types": dict(error_types.most_common(10)),
            "recent_errors": errors[-10:]  # 最近 10 条
        }
    
    def detect_anomalies(self) -> list:
        """检测异常模式"""
        anomalies = []
        
        analysis = self.analyze_errors(hours=1)
        
        # 检测错误率突增
        if analysis["total_errors"] > 100:
            anomalies.append({
                "type": "high_error_rate",
                "message": f"过去1小时错误数: {analysis['total_errors']}"
            })
        
        # 检测重复错误
        for error_type, count in analysis["error_types"].items():
            if count > 50:
                anomalies.append({
                    "type": "repeated_error",
                    "message": f"{error_type}: {count} 次"
                })
        
        return anomalies

# 使用示例
if __name__ == "__main__":
    analyzer = LogAnalyzer("logs/scanner.log")
    
    # 分析错误
    analysis = analyzer.analyze_errors(hours=24)
    print(f"过去24小时:")
    print(f"  错误: {analysis['total_errors']}")
    print(f"  警告: {analysis['total_warnings']}")
    print(f"\n错误类型:")
    for error_type, count in analysis["error_types"].items():
        print(f"  {error_type}: {count}")
    
    # 检测异常
    anomalies = analyzer.detect_anomalies()
    if anomalies:
        print(f"\n⚠️  检测到 {len(anomalies)} 个异常:")
        for a in anomalies:
            print(f"  - {a['message']}")
```

---

## 六、Prometheus + Grafana 集成

### Prometheus 配置
```yaml
# prometheus.yml
global:
  scrape_interval: 15s

scrape_configs:
  - job_name: 'scanner'
    static_configs:
      - targets: ['localhost:8080']
```

### Grafana Dashboard JSON
```json
{
  "dashboard": {
    "title": "BSC Scanner Monitoring",
    "panels": [
      {
        "title": "Contracts Scanned (24h)",
        "targets": [
          {
            "expr": "scanner_contracts_total"
          }
        ]
      },
      {
        "title": "High Risk Contracts",
        "targets": [
          {
            "expr": "scanner_high_risk_total"
          }
        ]
      },
      {
        "title": "Memory Usage",
        "targets": [
          {
            "expr": "system_memory_percent"
          }
        ]
      },
      {
        "title": "CPU Usage",
        "targets": [
          {
            "expr": "system_cpu_percent"
          }
        ]
      }
    ]
  }
}
```

---

## 七、自动恢复机制

### 服务自动重启
```bash
# /etc/systemd/system/scanner.service
[Unit]
Description=BSC Scanner Service
After=network.target

[Service]
Type=simple
User=scanner
WorkingDirectory=/home/scanner/bsc-scanner
ExecStart=/home/scanner/bsc-scanner/venv/bin/python src/main.py
Restart=always
RestartSec=10
StandardOutput=append:/var/log/scanner/stdout.log
StandardError=append:/var/log/scanner/stderr.log

# 健康检查
ExecStartPost=/bin/sleep 5
ExecStartPost=/usr/bin/curl -f http://localhost:8080/health

[Install]
WantedBy=multi-user.target
```

### 自动清理脚本
```python
# scripts/auto_cleanup.py
import time
from pathlib import Path
from src.database import Database

def auto_cleanup():
    """自动清理"""
    db = Database()
    
    # 清理旧数据
    cutoff_ms = int((time.time() - 7 * 86400) * 1000)
    deleted = db.execute(
        "DELETE FROM contracts WHERE created_at < ?",
        (cutoff_ms,)
    ).rowcount
    db.commit()
    
    print(f"✅ 清理了 {deleted} 条旧数据")
    
    # VACUUM
    db_path = Path("data/scanner.db")
    size_before = db_path.stat().st_size / (1024 * 1024)
    
    if size_before > 2000:  # > 2GB
        db.execute("VACUUM")
        size_after = db_path.stat().st_size / (1024 * 1024)
        print(f"✅ VACUUM 完成: {size_before:.2f}MB → {size_after:.2f}MB")
    
    db.close()

if __name__ == "__main__":
    auto_cleanup()
```

---

## 八、监控检查清单

### 每日检查
- [ ] 系统资源使用率正常
- [ ] RPC 节点全部可用
- [ ] 数据库大小未超限
- [ ] 错误日志无异常
- [ ] 扫描性能未退化

### 每周检查
- [ ] 清理旧数据
- [ ] 备份数据库
- [ ] 更新依赖
- [ ] 审查告警规则

### 每月检查
- [ ] 性能基准测试
- [ ] 容量规划
- [ ] 灾难恢复演练

---

## 九、告警规则示例

```python
# 监控规则配置
ALERT_RULES = {
    "memory": {
        "warning": 85,
        "critical": 95
    },
    "cpu": {
        "warning": 80,
        "critical": 95
    },
    "disk": {
        "warning": 90,
        "critical": 95
    },
    "error_rate": {
        "warning": 10,  # 每小时
        "critical": 50
    },
    "scan_duration": {
        "warning": 30,  # 秒
        "critical": 60
    }
}
```

---

## 十、快速部署

```bash
# 1. 安装依赖
pip install psutil aiohttp requests

# 2. 启动健康检查服务
python src/health_check.py &

# 3. 启动资源监控
python scripts/monitor_resources.py &

# 4. 配置 systemd 自动重启
sudo cp scanner.service /etc/systemd/system/
sudo systemctl enable scanner
sudo systemctl start scanner

# 5. 验证
curl http://localhost:8080/health
```
