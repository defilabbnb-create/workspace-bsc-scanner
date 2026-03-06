"""BSC 新合约部署监听模块 - 全面重构版"""
import asyncio
import logging
import json
import signal
import os
import requests
from pathlib import Path
from datetime import datetime, timezone, timedelta
from concurrent.futures import ThreadPoolExecutor
from web3 import Web3
from websockets import connect

from .config import Config
from .bsc_chain import BscChain
from .scanner import Scanner
from .async_analyzer import AsyncDAppAnalyzer
from .telegram_sniper import TelegramSniper
from .db import Database
from .dapp_classifier import DAppClassifier

log = logging.getLogger(__name__)


class EnhancedContractMonitor:
    """增强版合约监听器 - 实时监听 + 活跃度分流 + 云端联动"""
    
    def __init__(self, min_balance_bnb: float = 0.0, enable_push: bool = False):
        self.min_balance_bnb = min_balance_bnb
        self.enable_push = enable_push or os.getenv("TG_PUSH") == "1"
        
        # 核心组件
        self.chain = BscChain()
        self.scanner = Scanner()
        self.async_analyzer = AsyncDAppAnalyzer(max_concurrent=3)
        self.telegram_sniper = TelegramSniper()
        self.db = Database()
        self.classifier = DAppClassifier()
        
        # 数据目录
        self.data_dir = Path("data")
        self.source_dir = self.data_dir / "raw_source"
        self.bytecode_dir = self.data_dir / "bytecode"
        self.source_dir.mkdir(parents=True, exist_ok=True)
        self.bytecode_dir.mkdir(parents=True, exist_ok=True)
        
        # 运行状态
        self._running = False
        self._executor = ThreadPoolExecutor(max_workers=5)
        
        # 统计数据
        self._stats = {
            "blocks": 0,
            "contracts": 0,
            "opensource": 0,
            "closed_source": 0,
            "high_activity": 0,
            "scanned": 0,
            "alerts": 0,
            "errors": 0,
        }
        
        self._pending_contracts = set()
        self._activity_tracker = {}
        self._recheck_task = None
        self._recheck_interval_seconds = 60

    @staticmethod
    def _build_source_recheck_schedule() -> list[str]:
        return ['T+10m', 'T+30m', 'T+1h', 'T+3h', 'T+6h', 'T+12h', 'T+24h']

    @staticmethod
    def _schedule_token_to_seconds(token: str) -> int:
        if not token.startswith('T+'):
            return 0
        value = token[2:]
        if value.endswith('m'):
            return int(value[:-1]) * 60
        if value.endswith('h'):
            return int(value[:-1]) * 3600
        return 0

    def _next_due_at_from_token(self, token: str) -> str:
        return (datetime.now(timezone.utc) + timedelta(seconds=self._schedule_token_to_seconds(token))).isoformat()

    def _extract_next_recheck(self, metadata: dict) -> tuple[str | None, list[str]]:
        schedule = list(metadata.get('source_recheck_schedule') or [])
        if not schedule:
            return None, []
        next_token = schedule.pop(0)
        return next_token, schedule

    async def _run_source_recheck_loop(self):
        while self._running:
            try:
                await self._process_due_source_rechecks(limit=20)
            except Exception as e:
                log.warning(f"源码回查循环异常: {e}")
            await asyncio.sleep(self._recheck_interval_seconds)

    async def _process_due_source_rechecks(self, limit: int = 20):
        due_contracts = self.db.get_due_source_rechecks(limit=limit)
        if due_contracts:
            log.info(f"🔄 本轮待源码回查: {len(due_contracts)} 个")
        for item in due_contracts:
            await self._recheck_pending_source_contract(item)

    async def _recheck_pending_source_contract(self, item: dict):
        address = item['address']
        metadata = item.get('metadata') or {}
        source_info = await self._check_opensource_status(address)
        attempts = int(metadata.get('source_recheck_attempts', 0)) + 1

        if source_info.get('is_opensource'):
            self._save_source_code(address, source_info['source_code'])
            updated_metadata = {
                **metadata,
                'contract_name': source_info.get('contract_name', metadata.get('contract_name', '')),
                'compiler': source_info.get('compiler', metadata.get('compiler', '')),
                'lifecycle_state': 'source-ready',
                'source_recheck_pending': False,
                'source_recheck_attempts': attempts,
                'source_recheck_next_due_at': None,
                'source_recheck_last_checked_at': datetime.now(timezone.utc).isoformat(),
            }
            self.db.update_observed_contract_source_state(
                address,
                is_opensource=True,
                source_code_saved=True,
                bytecode_saved=bool(item.get('bytecode_saved')),
                source_type='source',
                scan_status='collected',
                metadata_patch=updated_metadata,
            )
            log.info(f"✅ 源码回查命中: {address[:16]}...")
            await self._scan_priority_contract(address, updated_metadata)
            return

        next_token, remaining_schedule = self._extract_next_recheck(metadata)
        metadata_patch = {
            **metadata,
            'lifecycle_state': 'pending-source',
            'source_recheck_pending': bool(next_token),
            'source_recheck_attempts': attempts,
            'source_recheck_schedule': remaining_schedule,
            'source_recheck_last_checked_at': datetime.now(timezone.utc).isoformat(),
            'source_recheck_next_due_at': self._next_due_at_from_token(next_token) if next_token else None,
        }
        self.db.update_observed_contract_source_state(
            address,
            is_opensource=False,
            source_code_saved=False,
            bytecode_saved=bool(item.get('bytecode_saved')),
            source_type='bytecode',
            scan_status=item.get('scan_status') or 'collected',
            metadata_patch=metadata_patch,
        )
        log.info(f"⏳ 源码仍未开放: {address[:16]}... attempts={attempts} next={next_token or 'done'}")

    async def _scan_priority_contract(self, address: str, metadata: dict):
        monitor_context = dict(metadata.get('monitor_context') or {})
        priority = metadata.get('priority', 'NORMAL')
        monitor_context.update({
            'priority': priority,
            'reason': metadata.get('priority_reason', ''),
            'interrupt_background_jobs': priority == 'TOP_PRIORITY',
            'is_new_contract': monitor_context.get('is_new_contract', True),
            'balance_wei': monitor_context.get('balance_wei') or '0',
        })
        use_ai = metadata.get('broad_category') == 'dapp' or priority == 'TOP_PRIORITY'
        try:
            report = await asyncio.to_thread(
                self.scanner.scan,
                address,
                use_ai,
                True,
                False,
                None,
                monitor_context,
            )
            self.db.update_observed_contract_scan_result(address, 'scanned', report)
            self._stats['scanned'] += 1
            log.info(f"✅ 优先扫描完成: {address[:16]}... risk={report.get('risk_score', 0)}")
        except Exception as e:
            log.error(f"优先扫描失败 {address[:10]}...: {e}")
            self._stats['errors'] += 1
    
    async def _subscribe_new_heads(self, ws_url: str):
        """订阅新区块"""
        sub_msg = json.dumps({
            "jsonrpc": "2.0", "id": 1,
            "method": "eth_subscribe", "params": ["newHeads"]
        })
        
        async with connect(ws_url, close_timeout=5, ping_interval=20, ping_timeout=10) as ws:
            await ws.send(sub_msg)
            resp = json.loads(await ws.recv())
            if "error" in resp:
                raise Exception(f"订阅失败: {resp['error']}")
            
            log.info(f"✅ 已订阅新区块: {ws_url}")
            
            async for message in ws:
                data = json.loads(message)
                if "params" in data and "result" in data["params"]:
                    block_hex = data["params"]["result"].get("number")
                    if block_hex:
                        yield int(block_hex, 16)
    
    async def _subscribe_pending_txs(self, ws_url: str):
        """订阅 Pending Transactions（活跃度监控）"""
        sub_msg = json.dumps({
            "jsonrpc": "2.0", "id": 2,
            "method": "eth_subscribe", "params": ["newPendingTransactions"]
        })
        
        try:
            async with connect(ws_url, close_timeout=5, ping_interval=20, ping_timeout=10) as ws:
                await ws.send(sub_msg)
                resp = json.loads(await ws.recv())
                if "error" in resp:
                    log.warning(f"Pending TX 订阅失败: {resp['error']}")
                    return
                
                log.info("✅ 已订阅 Pending Transactions")
                
                async for message in ws:
                    data = json.loads(message)
                    if "params" in data and "result" in data["params"]:
                        tx_hash = data["params"]["result"]
                        await self._track_pending_tx(tx_hash)
        except Exception as e:
            log.warning(f"Pending TX 监控错误: {e}")
    
    async def _track_pending_tx(self, tx_hash: str):
        """追踪 Pending Transaction 活跃度"""
        try:
            tx = self.chain.w3.eth.get_transaction(tx_hash)
            if tx and tx.to:
                address = Web3.to_checksum_address(tx.to)
                
                # 更新活跃度计数
                self._activity_tracker[address] = self._activity_tracker.get(address, 0) + 1
                
                # 识别高活跃度地址（短时间内交易量激增）
                if self._activity_tracker[address] >= 10:  # 阈值：10 笔交易
                    if address not in self._pending_contracts:
                        self._pending_contracts.add(address)
                        self._stats["high_activity"] += 1
                        log.info(f"🎯 高活跃度地址: {address} ({self._activity_tracker[address]} 笔交易)")
                        
                        # 异步分析
                        asyncio.create_task(self._analyze_high_activity_contract(address))
        except Exception as e:
            log.debug(f"Pending TX 追踪错误: {e}")
    
    async def _analyze_high_activity_contract(self, address: str):
        """分析高活跃度合约"""
        try:
            # 获取字节码
            bytecode = self.chain.w3.eth.get_code(address).hex()
            
            if len(bytecode) < 10:
                return
            
            # 检查开源状态
            source_info = await self._check_opensource_status(address)
            
            if source_info['is_opensource']:
                # 保存源码
                self._save_source_code(address, source_info['source_code'])
                self._stats["opensource"] += 1
            else:
                # 保存字节码
                self._save_bytecode(address, bytecode)
                self._stats["closed_source"] += 1
            
            # 推送到异步分析器
            await self._dispatch_to_analyzer(address, bytecode, source_info.get('source_code'))
            
        except Exception as e:
            log.error(f"高活跃度合约分析失败 {address[:10]}...: {e}")
    
    async def _check_opensource_status(self, address: str) -> dict:
        """检查合约开源状态（BscScan API）"""
        if not Config.BSCSCAN_API_KEY:
            return {'is_opensource': False}
        
        try:
            url = f"{Config.BSCSCAN_BASE}?module=contract&action=getsourcecode&address={address}&apikey={Config.BSCSCAN_API_KEY}"
            
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None,
                lambda: requests.get(url, timeout=10)
            )
            
            data = response.json()
            
            if data.get("status") == "1" and data.get("result"):
                result = data["result"][0]
                source_code = result.get("SourceCode", "")
                
                if source_code and source_code != "":
                    return {
                        'is_opensource': True,
                        'source_code': source_code,
                        'contract_name': result.get("ContractName", "Unknown"),
                        'compiler': result.get("CompilerVersion", "Unknown"),
                    }
            
            return {'is_opensource': False}
            
        except Exception as e:
            log.warning(f"BscScan API 查询失败: {e}")
            return {'is_opensource': False}
    
    def _save_source_code(self, address: str, source_code: str):
        """保存源码到 data/raw_source/"""
        try:
            filename = f"{address}.sol"
            filepath = self.source_dir / filename
            filepath.write_text(source_code, encoding='utf-8')
            log.info(f"✅ 源码已保存: {filepath}")
        except Exception as e:
            log.error(f"保存源码失败: {e}")
    
    def _save_bytecode(self, address: str, bytecode: str):
        """保存字节码到 data/bytecode/"""
        try:
            filename = f"{address}.bin"
            filepath = self.bytecode_dir / filename
            filepath.write_text(bytecode, encoding='utf-8')
            log.info(f"✅ 字节码已保存: {filepath}")
        except Exception as e:
            log.error(f"保存字节码失败: {e}")
    
    async def _dispatch_to_analyzer(self, address: str, bytecode: str, source_code: str = None):
        """分发到异步分析器"""
        try:
            result = await self.async_analyzer.analyze_contract_async(
                address=address,
                bytecode=bytecode,
                source_code=source_code
            )
            
            self._stats["scanned"] += 1
            
            # 检查是否需要告警
            if self.telegram_sniper.should_alert(result):
                alert_data = self.telegram_sniper.create_alert_data(result)
                
                if self.enable_push:
                    success = self.telegram_sniper.send_alert(alert_data)
                    if success:
                        self._stats["alerts"] += 1
                else:
                    log.info(f"🚨 告警（未推送）: {address[:10]}... - {alert_data['summary']}")
            
        except Exception as e:
            log.error(f"分析器分发失败: {e}")
            self._stats["errors"] += 1
    
    async def _process_block(self, block_number: int):
        """处理新区块，找出新合约部署"""
        try:
            block = self.chain.w3.eth.get_block(block_number, full_transactions=True)
            txs = block.transactions
            self._stats["blocks"] += 1
            
            new_contracts = []
            
            for tx in txs:
                try:
                    # 合约创建交易（to 为 None）
                    if tx.to is not None:
                        continue
                    
                    receipt = self.chain.w3.eth.get_transaction_receipt(tx.hash)
                    if not receipt or not receipt.contractAddress:
                        continue
                    
                    contract_addr = Web3.to_checksum_address(receipt.contractAddress)
                    new_contracts.append(contract_addr)
                    self._stats["contracts"] += 1
                    
                except Exception as e:
                    log.debug(f"TX 解析错误: {e}")
                    continue
            
            if new_contracts:
                log.info(f"📦 区块 #{block_number}: {len(new_contracts)} 个新合约")
                
                # 异步处理每个新合约
                for addr in new_contracts:
                    asyncio.create_task(self._process_new_contract(addr, block_number))
            
        except Exception as e:
            log.error(f"区块 #{block_number} 处理错误: {e}")
    
    async def _process_new_contract(self, address: str, block_number: int):
        """处理新合约"""
        try:
            balance_wei = self.chain.w3.eth.get_balance(address)
            bytecode = self.chain.w3.eth.get_code(address).hex()

            if len(bytecode) < 10:
                return

            source_info = await self._check_opensource_status(address)
            is_opensource = source_info['is_opensource']
            source_saved = False
            bytecode_saved = False

            if is_opensource:
                self._save_source_code(address, source_info['source_code'])
                source_saved = True
                self._stats["opensource"] += 1
            else:
                self._save_bytecode(address, bytecode)
                bytecode_saved = True
                self._stats["closed_source"] += 1

            # 自动分类
            classification = self.classifier.analyze_contract(address, bytecode)
            broad_category = classification.get('broad_category', 'other')
            subtype = classification.get('subtype', 'unknown')

            priority = 'TOP_PRIORITY' if balance_wei >= 100 * 10**18 else 'NORMAL'
            priority_reason = 'high_balance_new_contract' if priority == 'TOP_PRIORITY' else 'new_contract_default'
            lifecycle_state = 'source-ready' if is_opensource else 'pending-source'
            source_recheck_schedule = [] if is_opensource else self._build_source_recheck_schedule()
            next_recheck_token, remaining_schedule = self._extract_next_recheck({
                'source_recheck_schedule': source_recheck_schedule,
            })

            log.info(
                f"  📍 {address[:16]}... - {broad_category}/{subtype} | "
                f"{'开源' if is_opensource else '未开源'} | balance={balance_wei / 10**18:.6f} BNB | "
                f"priority={priority}"
            )

            observed_metadata = {
                'contract_name': source_info.get('contract_name', ''),
                'compiler': source_info.get('compiler', ''),
                'detected_by': 'new_heads',
                'broad_category': broad_category,
                'subtype': subtype,
                'function_count': classification.get('function_count', 0),
                'lifecycle_state': lifecycle_state,
                'source_recheck_schedule': remaining_schedule,
                'source_recheck_pending': not is_opensource,
                'source_recheck_attempts': 0,
                'source_recheck_last_checked_at': datetime.now(timezone.utc).isoformat(),
                'source_recheck_next_due_at': self._next_due_at_from_token(next_recheck_token) if next_recheck_token else None,
                'priority': priority,
                'priority_reason': priority_reason,
                'monitor_context': {
                    'is_new_contract': True,
                    'balance_wei': str(balance_wei),
                    'priority': priority,
                    'reason': priority_reason,
                },
            }

            self.db.save_observed_contract(
                address=address,
                first_seen_block=block_number,
                balance_wei=balance_wei,
                is_opensource=is_opensource,
                source_code_saved=source_saved,
                bytecode_saved=bytecode_saved,
                source_type='source' if is_opensource else 'bytecode',
                scan_status='collected',
                metadata=observed_metadata,
            )

            if is_opensource or priority == 'TOP_PRIORITY':
                await self._scan_priority_contract(address, observed_metadata)

        except Exception as e:
            log.error(f"新合约处理失败 {address[:10]}...: {e}")
            self._stats["errors"] += 1
    
    async def run(self):
        """启动监听"""
        self._running = True
        
        log.info("="*60)
        log.info("🚀 BSC 增强版合约监听器启动")
        log.info("="*60)
        log.info(f"最小余额过滤: {'关闭（采集全部新建合约）' if self.min_balance_bnb <= 0 else f'{self.min_balance_bnb} BNB'}")
        log.info(f"Telegram 推送: {'启用' if self.enable_push else '禁用'}")
        log.info(f"当前区块: #{self.chain.w3.eth.block_number}")
        log.info(f"数据目录: {self.data_dir.absolute()}")
        log.info("="*60)
        
        # 启动 Pending TX 监控（后台任务）
        ws_url = Config.BSC_WSS[0] if Config.BSC_WSS else None
        if ws_url:
            asyncio.create_task(self._subscribe_pending_txs(ws_url))

        # 启动 pending-source 回查循环
        self._recheck_task = asyncio.create_task(self._run_source_recheck_loop())
        
        # 主循环：监听新区块
        while self._running:
            try:
                ws_url = Config.BSC_WSS[0] if Config.BSC_WSS else None
                if not ws_url:
                    log.error("未配置 BSC WSS 节点")
                    break
                
                log.info(f"连接到 {ws_url}...")
                
                async for block_number in self._subscribe_new_heads(ws_url):
                    if not self._running:
                        break
                    await self._process_block(block_number)
                    
            except Exception as e:
                log.warning(f"WS 断开: {e}，3秒后重连...")
                await asyncio.sleep(3)
        
        if self._recheck_task:
            self._recheck_task.cancel()
        self._executor.shutdown(wait=False)
        
        # 输出统计
        log.info("="*60)
        log.info("📊 监听器统计")
        log.info("="*60)
        for key, value in self._stats.items():
            log.info(f"  {key}: {value}")
        log.info("="*60)
    
    def stop(self):
        """停止监听"""
        self._running = False
        log.info("🛑 监听器停止中...")


async def monitor(min_balance_bnb: float = 0.0, enable_push: bool = False):
    """启动监听器"""
    mon = EnhancedContractMonitor(min_balance_bnb=min_balance_bnb, enable_push=enable_push)
    
    loop = asyncio.get_event_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, mon.stop)
        except NotImplementedError:
            pass
    
    await mon.run()


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description="BSC 增强版合约监听器")
    parser.add_argument("--min-balance", type=float, default=0.0,
                        help="最小 BNB 余额阈值")
    parser.add_argument("--push", action="store_true",
                        help="启用 Telegram 推送")
    parser.add_argument("-v", "--verbose", action="store_true",
                        help="详细日志")
    
    args = parser.parse_args()
    
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%H:%M:%S"
    )
    
    try:
        asyncio.run(monitor(min_balance_bnb=args.min_balance, enable_push=args.push))
    except KeyboardInterrupt:
        log.info("✅ 用户停止")


if __name__ == "__main__":
    main()
