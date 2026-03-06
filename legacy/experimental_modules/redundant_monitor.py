"""
多节点冗余监听器 - 参考 Flashbots/Blocknative 最佳实践
"""
import asyncio
import logging
from typing import List, AsyncIterator
from websockets import connect
import json

log = logging.getLogger(__name__)


class RedundantMonitor:
    """多节点冗余监听器 - 竞速模式"""
    
    def __init__(self):
        self.rpc_nodes = [
            "wss://bsc-ws-node.nariox.org:443",
            "wss://bsc.publicnode.com",
            "wss://bsc-mainnet.nodereal.io/ws/v1/64a9df0874fb4a93b9d0a3849de012d3",
        ]
        self.active_connections = {}
        self.block_seen = set()  # 去重
    
    async def multi_node_subscribe(self) -> AsyncIterator[int]:
        """多节点并行订阅，取最快的"""
        
        # 为每个节点创建订阅任务
        tasks = [
            asyncio.create_task(self._subscribe_single_node(url, idx))
            for idx, url in enumerate(self.rpc_nodes)
        ]
        
        # 竞速队列
        block_queue = asyncio.Queue()
        
        # 启动所有订阅
        for task in tasks:
            asyncio.create_task(self._feed_queue(task, block_queue))
        
        # 从队列中取最快的结果
        while True:
            try:
                block_num = await asyncio.wait_for(block_queue.get(), timeout=30)
                
                # 去重
                if block_num not in self.block_seen:
                    self.block_seen.add(block_num)
                    
                    # 清理旧区块（保留最近 100 个）
                    if len(self.block_seen) > 100:
                        min_block = min(self.block_seen)
                        self.block_seen.discard(min_block)
                    
                    yield block_num
                    
            except asyncio.TimeoutError:
                log.warning("⚠️ 所有节点超时，重新连接...")
                # 重启所有任务
                for task in tasks:
                    task.cancel()
                tasks = [
                    asyncio.create_task(self._subscribe_single_node(url, idx))
                    for idx, url in enumerate(self.rpc_nodes)
                ]
    
    async def _subscribe_single_node(self, ws_url: str, node_id: int) -> AsyncIterator[int]:
        """订阅单个节点"""
        retry_count = 0
        max_retries = 5
        
        while retry_count < max_retries:
            try:
                log.info(f"[Node {node_id}] 连接: {ws_url[:50]}...")
                
                async with connect(
                    ws_url,
                    close_timeout=5,
                    ping_interval=20,
                    ping_timeout=10
                ) as ws:
                    # 订阅新区块
                    sub_msg = json.dumps({
                        "jsonrpc": "2.0",
                        "id": 1,
                        "method": "eth_subscribe",
                        "params": ["newHeads"]
                    })
                    
                    await ws.send(sub_msg)
                    resp = json.loads(await ws.recv())
                    
                    if "error" in resp:
                        log.error(f"[Node {node_id}] 订阅失败: {resp['error']}")
                        retry_count += 1
                        await asyncio.sleep(2 ** retry_count)
                        continue
                    
                    log.info(f"✅ [Node {node_id}] 订阅成功")
                    retry_count = 0  # 重置重试计数
                    
                    # 接收区块
                    async for message in ws:
                        try:
                            data = json.loads(message)
                            if "params" in data and "result" in data["params"]:
                                block_hex = data["params"]["result"].get("number")
                                if block_hex:
                                    block_num = int(block_hex, 16)
                                    yield block_num
                        except Exception as e:
                            log.debug(f"[Node {node_id}] 解析错误: {e}")
                            continue
                            
            except Exception as e:
                log.warning(f"[Node {node_id}] 连接错误: {e}")
                retry_count += 1
                await asyncio.sleep(2 ** retry_count)
        
        log.error(f"❌ [Node {node_id}] 达到最大重试次数，放弃")
    
    async def _feed_queue(self, task, queue):
        """将任务结果喂给队列"""
        try:
            async for block_num in task:
                await queue.put(block_num)
        except asyncio.CancelledError:
            pass
        except Exception as e:
            log.error(f"Feed queue error: {e}")


class ReorgHandler:
    """区块重组处理器"""
    
    def __init__(self, confirmed_depth: int = 12):
        self.confirmed_depth = confirmed_depth
        self.block_buffer = {}  # {block_num: block_data}
        self.latest_block = 0
    
    def add_block(self, block_num: int, block_data: dict) -> dict:
        """添加区块到缓冲区"""
        self.block_buffer[block_num] = block_data
        self.latest_block = max(self.latest_block, block_num)
        
        # 返回已确认的区块
        confirmed_num = self.latest_block - self.confirmed_depth
        
        if confirmed_num in self.block_buffer:
            confirmed_block = self.block_buffer.pop(confirmed_num)
            
            # 清理更旧的区块
            old_blocks = [n for n in self.block_buffer if n < confirmed_num]
            for n in old_blocks:
                self.block_buffer.pop(n, None)
            
            return confirmed_block
        
        return None
    
    def detect_reorg(self, block_num: int, parent_hash: str) -> bool:
        """检测区块重组"""
        if block_num - 1 in self.block_buffer:
            prev_block = self.block_buffer[block_num - 1]
            if prev_block.get('hash') != parent_hash:
                log.warning(f"🔄 检测到区块重组: #{block_num}")
                return True
        return False
