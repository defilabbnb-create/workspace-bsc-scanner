"""KV Cache 优化与内存管理"""
import logging
import psutil
import os
from pathlib import Path

log = logging.getLogger(__name__)


class MemoryOptimizer:
    """内存优化器 - 管理 122B 模型的 KV Cache"""
    
    def __init__(self):
        self.process = None
        self.max_memory_gb = 400  # M3 Ultra 512GB 中预留 400GB 给模型
        
    def get_model_memory_usage(self) -> dict:
        """获取模型进程内存使用情况"""
        try:
            # 查找 mlx_lm.server 进程
            for proc in psutil.process_iter(['pid', 'name', 'cmdline', 'memory_info']):
                try:
                    cmdline = proc.info.get('cmdline', [])
                    if cmdline and 'mlx_lm.server' in ' '.join(cmdline):
                        memory_info = proc.info['memory_info']
                        memory_gb = memory_info.rss / (1024 ** 3)
                        
                        return {
                            'pid': proc.info['pid'],
                            'memory_gb': round(memory_gb, 2),
                            'memory_percent': round(memory_gb / self.max_memory_gb * 100, 2),
                            'status': 'healthy' if memory_gb < self.max_memory_gb * 0.9 else 'warning'
                        }
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
            
            return {'status': 'not_found'}
        except Exception as e:
            log.error(f"获取内存使用失败: {e}")
            return {'status': 'error', 'error': str(e)}
    
    def check_memory_health(self) -> bool:
        """检查内存健康状态"""
        usage = self.get_model_memory_usage()
        
        if usage.get('status') == 'warning':
            log.warning(f"⚠️  内存使用过高: {usage['memory_gb']}GB ({usage['memory_percent']}%)")
            return False
        elif usage.get('status') == 'healthy':
            log.info(f"✅ 内存使用正常: {usage['memory_gb']}GB ({usage['memory_percent']}%)")
            return True
        else:
            log.warning(f"⚠️  无法检测内存状态: {usage.get('status')}")
            return True
    
    def optimize_kv_cache(self) -> dict:
        """优化 KV Cache 配置"""
        recommendations = {
            'current_config': {
                'max_tokens': 4096,
                'decode_concurrency': 8,
                'prompt_concurrency': 4,
            },
            'optimized_config': {
                'max_tokens': 8192,  # 提升到 8K
                'decode_concurrency': 16,  # 提升并发
                'prompt_concurrency': 8,
                'kv_cache_size': '350GB',  # 预留 350GB 给 KV Cache
            },
            'restart_command': """
# 停止当前模型
pkill -f "mlx_lm.server.*1234"

# 启动优化配置
mlx_lm.server \\
  --model /Users/v188/.lmstudio/models/inferencerlabs/Qwen3.5-122B-A10B-MLX-9bit-finetuned \\
  --port 1234 \\
  --host 0.0.0.0 \\
  --max-tokens 8192 \\
  --temp 0.7 \\
  --top-p 0.9 \\
  --decode-concurrency 16 \\
  --prompt-concurrency 8 \\
  --trust-remote-code \\
  --chat-template-args '{"enable_thinking":false}' \\
  > logs/mlx_122b.log 2>&1 &
""",
            'memory_tips': [
                '定期清理过期对话历史（保留 SOUL.md + 项目架构）',
                '长时间运行后重启模型服务（每 24 小时）',
                '监控内存使用，超过 90% 时触发清理',
                '使用 --max-tokens 8192 提升长序列处理能力',
            ]
        }
        
        return recommendations
    
    def cleanup_old_conversations(self, workspace: str = "/Users/v188/workspace-bsc-scanner"):
        """清理过期对话历史"""
        workspace_path = Path(workspace)
        
        # 保留的核心文件
        keep_files = {
            'SOUL.md',
            'AGENTS.md',
            'USER.md',
            'MEMORY.md',
            'TOOLS.md',
            'HEARTBEAT.md',
            'IDENTITY.md',
        }
        
        # 保留的目录
        keep_dirs = {
            'src',
            'data',
            'reports',
            'logs',
            'memory',
            'skills',
        }
        
        log.info("🧹 开始清理过期文件...")
        
        cleaned = []
        for item in workspace_path.iterdir():
            if item.is_file():
                # 清理临时文件
                if item.name.startswith('.') or item.suffix in ['.pyc', '.tmp', '.cache']:
                    try:
                        item.unlink()
                        cleaned.append(str(item))
                        log.info(f"  删除: {item.name}")
                    except Exception as e:
                        log.warning(f"  无法删除 {item.name}: {e}")
        
        log.info(f"✅ 清理完成，删除 {len(cleaned)} 个文件")
        return cleaned


class ConversationManager:
    """对话历史管理器"""
    
    def __init__(self, max_history: int = 50):
        self.max_history = max_history
    
    def get_essential_context(self) -> list[str]:
        """获取必要的上下文文件"""
        essential = [
            '/Users/v188/workspace-bsc-scanner/SOUL.md',
            '/Users/v188/workspace-bsc-scanner/AGENTS.md',
            '/Users/v188/workspace-bsc-scanner/MEMORY.md',
            '/Users/v188/workspace-bsc-scanner/memory/2026-03-05.md',
        ]
        
        context = []
        for filepath in essential:
            path = Path(filepath)
            if path.exists():
                context.append(f"=== {path.name} ===\n{path.read_text(encoding='utf-8')}\n")
        
        return context
    
    def get_project_architecture(self) -> str:
        """获取项目架构索引"""
        architecture = """
# BSC Scanner 项目架构索引

## 核心模块
- scanner.py: 主扫描器（串联所有模块）
- bsc_chain.py: BSC 链交互
- static_analyzer.py: 静态分析（15+ 类漏洞检测）
- honeypot.py: 蜜罐检测（9 种模式）
- ai_auditor.py: AI 审计
- db.py: SQLite 存储

## 新增模块
- shadow_scanner.py: 影子扫描（实时监控新部署合约）
- audit_report.py: 自动化审计报告生成（PoC + 修复建议）

## 前端
- dashboard.py: Web3 黑客风格 Dashboard（Tailwind CSS + Plotly）

## 依赖关系
Scanner → BscChain, StaticAnalyzer, AIAuditor, Database
Dashboard → Scanner, Database, ShadowScanner
Monitor → Scanner, SignalFilter, TelegramPusher

## 检测能力
- 重入攻击（3种模式）
- 闪电贷攻击（4种模式）
- 价格操纵
- 预言机操纵
- 未检查调用
- delegatecall 风险
- 权限控制
- 蜜罐模式
- 黑名单机制
- 交易限制
"""
        return architecture


def optimize_system():
    """系统优化主函数"""
    print("="*60)
    print("🚀 BSC Scanner 性能优化")
    print("="*60)
    
    optimizer = MemoryOptimizer()
    
    # 1. 检查内存使用
    print("\n📊 内存使用情况:")
    usage = optimizer.get_model_memory_usage()
    
    if usage.get('status') == 'healthy':
        print(f"  ✅ PID: {usage['pid']}")
        print(f"  ✅ 内存: {usage['memory_gb']}GB ({usage['memory_percent']}%)")
    elif usage.get('status') == 'warning':
        print(f"  ⚠️  PID: {usage['pid']}")
        print(f"  ⚠️  内存: {usage['memory_gb']}GB ({usage['memory_percent']}%)")
        print(f"  ⚠️  建议重启模型服务")
    else:
        print(f"  ❌ 状态: {usage.get('status')}")
    
    # 2. 优化建议
    print("\n🔧 优化建议:")
    recommendations = optimizer.optimize_kv_cache()
    
    print("\n当前配置:")
    for key, value in recommendations['current_config'].items():
        print(f"  - {key}: {value}")
    
    print("\n优化配置:")
    for key, value in recommendations['optimized_config'].items():
        print(f"  - {key}: {value}")
    
    print("\n💡 内存优化技巧:")
    for tip in recommendations['memory_tips']:
        print(f"  • {tip}")
    
    # 3. 清理建议
    print("\n🧹 清理建议:")
    print("  • 定期运行: python3 scripts/optimize_memory.py")
    print("  • 清理临时文件和缓存")
    print("  • 保留核心文件: SOUL.md, AGENTS.md, MEMORY.md")
    
    return recommendations


if __name__ == "__main__":
    optimize_system()
