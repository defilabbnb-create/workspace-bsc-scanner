"""
分布式扫描任务队列 - Celery
"""
import logging
from celery import Celery
from typing import List, Dict

log = logging.getLogger(__name__)

# Celery 应用
app = Celery(
    'bsc_scanner',
    broker='redis://localhost:6379/0',
    backend='redis://localhost:6379/1'
)

# 配置
app.conf.update(
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='Asia/Shanghai',
    enable_utc=True,
    task_track_started=True,
    task_time_limit=300,  # 5 分钟超时
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=100,
)


@app.task(bind=True, max_retries=3, default_retry_delay=60)
def scan_contract_task(self, address: str, use_ai: bool = True) -> Dict:
    """扫描合约任务"""
    try:
        from src.scanner import Scanner
        
        log.info(f"[Worker] 扫描合约: {address}")
        
        scanner = Scanner()
        result = scanner.scan(address, use_ai=use_ai, save=True)
        
        log.info(f"[Worker] 完成: {address} - 风险 {result['risk_score']}")
        
        return result
        
    except Exception as e:
        log.error(f"[Worker] 扫描失败: {address} - {e}")
        
        # 重试
        if self.request.retries < self.max_retries:
            raise self.retry(exc=e)
        
        return {
            'address': address,
            'error': str(e),
            'status': 'failed'
        }


@app.task
def scan_batch_task(addresses: List[str], use_ai: bool = True) -> List[Dict]:
    """批量扫描任务"""
    from celery import group
    
    log.info(f"[Coordinator] 批量扫描: {len(addresses)} 个合约")
    
    # 创建任务组
    job = group(scan_contract_task.s(addr, use_ai) for addr in addresses)
    
    # 执行并等待结果
    result = job.apply_async()
    results = result.get(timeout=600)
    
    log.info(f"[Coordinator] 批量扫描完成: {len(results)} 个结果")
    
    return results


class DistributedScanner:
    """分布式扫描器"""
    
    def __init__(self):
        self.app = app
    
    def scan_async(self, address: str, use_ai: bool = True):
        """异步扫描单个合约"""
        task = scan_contract_task.delay(address, use_ai)
        return task
    
    def scan_batch_async(self, addresses: List[str], use_ai: bool = True):
        """异步批量扫描"""
        task = scan_batch_task.delay(addresses, use_ai)
        return task
    
    def scan_batch_sync(self, addresses: List[str], use_ai: bool = True, timeout: int = 600) -> List[Dict]:
        """同步批量扫描（等待结果）"""
        task = scan_batch_task.delay(addresses, use_ai)
        return task.get(timeout=timeout)
    
    def get_task_status(self, task_id: str) -> Dict:
        """获取任务状态"""
        task = self.app.AsyncResult(task_id)
        
        return {
            'task_id': task_id,
            'state': task.state,
            'ready': task.ready(),
            'successful': task.successful() if task.ready() else None,
            'result': task.result if task.ready() else None
        }


# 启动 Worker 的脚本
def start_worker(concurrency: int = 4):
    """启动 Celery Worker"""
    import subprocess
    
    cmd = [
        'celery',
        '-A', 'src.distributed_scanner',
        'worker',
        '--loglevel=info',
        f'--concurrency={concurrency}',
        '--pool=prefork'
    ]
    
    log.info(f"启动 Celery Worker (并发: {concurrency})")
    subprocess.run(cmd)


if __name__ == '__main__':
    # 启动 worker
    start_worker(concurrency=4)
