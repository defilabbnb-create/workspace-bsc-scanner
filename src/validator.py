"""PoA 验证器 - 静默沙盒自动验证"""
import logging
import subprocess
import json
import time
import re
from pathlib import Path
from typing import Dict, Optional, Tuple, List

log = logging.getLogger(__name__)


class PoAValidator:
    """PoA 验证器 - Anvil 影子分叉 + Forge 自动测试"""
    
    def __init__(self, model_client=None):
        self.model_client = model_client
        self.anvil_process = None
        self.anvil_port = 8545
        self.max_retry = 2  # 最多重试2次
        # BSC RPC 排序基于 2026-03-07 的并发稳定性压测结果：
        # - 单次最低延迟：https://bnb.api.onfinality.io/public
        #   但高并发下大量 429，不适合作为主生产入口。
        # - 并发生产优先：
        #   1) https://bsc.publicnode.com
        #   2) https://bnb.rpc.subquery.network/public
        #   3) https://bsc-dataseed2.binance.org/
        #   4) https://bsc-dataseed4.binance.org/
        # 当前 validator 的目标是“优先成功拉起本地 Anvil fork”，
        # 因此排序按当前机器上的综合稳定性优先，而不是单次最低延迟。
        self.rpc_candidates = [
            'https://bsc-dataseed2.binance.org/',
            'https://bsc.publicnode.com',
            'https://bsc-dataseed4.binance.org/',
            'https://bnb.rpc.subquery.network/public',
            'https://bsc-dataseed.binance.org/',
            'https://bsc-dataseed3.binance.org/',
            'https://bsc-dataseed1.binance.org/',
            'https://bsc-rpc.publicnode.com',
            'https://public-bsc-mainnet.fastnode.io',
            'https://public-bsc.nownodes.io',
            'https://binance.llamarpc.com',
            'https://bsc.drpc.org',
            'https://bnb.api.onfinality.io/public',
        ]
        self.active_rpc_url = self.rpc_candidates[0]

    def get_local_rpc_url(self) -> str:
        return f'http://127.0.0.1:{self.anvil_port}'
    
    def start_shadow_fork(self, block_number: Optional[int] = None) -> bool:
        """启动 Anvil 影子分叉"""
        try:
            for rpc_url in self.rpc_candidates:
                cmd = [
                    'anvil',
                    '--fork-url', rpc_url,
                    '--port', str(self.anvil_port),
                    '--silent'
                ]

                if block_number:
                    cmd.extend(['--fork-block-number', str(block_number)])

                log.info(f"🔧 启动 Anvil 影子分叉: {rpc_url}")
                self.anvil_process = subprocess.Popen(
                    cmd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True
                )

                time.sleep(3)
                if self.anvil_process.poll() is None:
                    self.active_rpc_url = rpc_url
                    log.info(f"✅ Anvil 已启动 (端口 {self.anvil_port}) | fork={rpc_url}")
                    return True

                stderr = ''
                try:
                    stderr = (self.anvil_process.stderr.read() or '')[:500]
                except Exception:
                    pass
                log.warning(f"⚠️ Anvil fork 失败: {rpc_url} | {stderr}")
                try:
                    self.anvil_process.kill()
                except Exception:
                    pass
                self.anvil_process = None

            log.error('❌ 所有 RPC 候选均无法启动 Anvil fork')
            return False

        except FileNotFoundError:
            log.error("❌ Anvil 未安装，请运行: curl -L https://foundry.paradigm.xyz | bash")
            return False
        except Exception as e:
            log.error(f"❌ Anvil 启动错误: {e}")
            return False
    
    def stop_shadow_fork(self):
        """停止 Anvil 影子分叉"""
        if self.anvil_process:
            self.anvil_process.terminate()
            self.anvil_process.wait(timeout=5)
            log.info("✅ Anvil 已停止")
    
    def compile_and_test(self, poa_path: Path) -> Tuple[bool, Dict]:
        """编译并测试 PoA 脚本"""
        if not poa_path.exists():
            return False, {'error': 'PoA 文件不存在'}
        
        try:
            log.info(f"🔨 编译并测试: {poa_path}")
            project_root = poa_path.parent.parent
            match_path = poa_path.relative_to(project_root)
            
            # 执行 forge test
            cmd = [
                'forge', 'test',
                '--match-path', str(match_path),
                '--json',
                '-vvv'
            ]
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=120,
                cwd=project_root
            )
            
            # 解析 JSON 输出
            try:
                # Forge 输出可能包含多行 JSON
                lines = result.stdout.strip().split('\n')
                test_results = []
                
                for line in lines:
                    if line.strip().startswith('{'):
                        try:
                            test_results.append(json.loads(line))
                        except:
                            continue
                
                # 查找测试结果（兼容 Foundry 不同 JSON 结构）
                for test_result in test_results:
                    parsed = self._extract_foundry_test_results(test_result)
                    if parsed is not None:
                        return self._parse_test_results(parsed)
                
                # 如果没有找到结构化结果，解析文本输出
                return self._parse_text_output(result.stdout, result.stderr)
                
            except Exception as e:
                log.warning(f"JSON 解析失败，尝试文本解析: {e}")
                return self._parse_text_output(result.stdout, result.stderr)
                
        except subprocess.TimeoutExpired:
            return False, {'error': '测试超时（120秒）'}
        except FileNotFoundError:
            return False, {'error': 'Forge 未安装'}
        except Exception as e:
            return False, {'error': str(e)}
    
    def _extract_foundry_test_results(self, payload: Dict) -> Optional[Dict]:
        """兼容不同 Foundry JSON 输出结构，提取包含 test_results 的节点"""
        if not isinstance(payload, dict):
            return None
        if 'test_results' in payload:
            return payload
        for value in payload.values():
            if isinstance(value, dict):
                nested = self._extract_foundry_test_results(value)
                if nested is not None:
                    return nested
        return None

    def _parse_test_results(self, test_result: Dict) -> Tuple[bool, Dict]:
        """解析 Forge 测试结果"""
        results = test_result.get('test_results', {})
        if not results:
            return False, {'error': '未找到 test_results'}

        for test_name, test_data in results.items():
            status = test_data.get('status')
            success = test_data.get('success')
            if success is None:
                success = status == 'Success'

            logs = test_data.get('logs', [])
            decoded_logs = test_data.get('decoded_logs', [])
            gas_used = 0
            kind = test_data.get('kind', {})
            if isinstance(kind, dict):
                unit = kind.get('Unit', {})
                if isinstance(unit, dict):
                    gas_used = unit.get('gas', 0)
            gas_used = test_data.get('gas_used', gas_used)

            if test_name.startswith('test'):
                return bool(success), {
                    'success': bool(success),
                    'logs': logs,
                    'decoded_logs': decoded_logs,
                    'gas_used': gas_used,
                    'test_name': test_name,
                }

        return False, {'error': '未找到测试函数'}
    
    def _parse_text_output(self, stdout: str, stderr: str) -> Tuple[bool, Dict]:
        """解析文本输出"""
        if '[PASS]' in stdout:
            return True, {
                'success': True,
                'logs': stdout.split('\n'),
                'raw_output': stdout,
            }

        error_msg = stderr if stderr else stdout
        return False, {
            'success': False,
            'error': error_msg,
            'raw_output': stdout,
        }
    
    def _extract_profit(self, logs: list) -> float:
        """从日志中提取利润"""
        for log in logs:
            if isinstance(log, str) and 'Profit:' in log:
                try:
                    return float(log.split('Profit:')[1].strip().split()[0])
                except:
                    pass
        return 0.0

    def estimate_gas_before_test(self, poa_path: Path) -> Dict:
        """测试前做 Gas 预估，避免无效重试"""
        try:
            cmd = [
                'forge', 'test',
                '--match-path', str(poa_path),
                '--gas-report',
                '-q'
            ]
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=90,
                cwd=poa_path.parent.parent
            )
            text = (result.stdout or '') + '\n' + (result.stderr or '')

            est = 0
            # 简单抽取 gas 样式数字（兼容不同 forge 输出）
            for line in text.splitlines():
                m = re.search(r"(gas|Gas).*?([0-9]{3,})", line)
                if m:
                    try:
                        est = max(est, int(m.group(2)))
                    except Exception:
                        pass

            return {
                'ok': True,
                'estimated_gas': est,
                'raw': text[:2000]
            }
        except Exception as e:
            return {
                'ok': False,
                'estimated_gas': 0,
                'error': str(e)
            }

    def extract_revert_info(self, error_log: str) -> Dict:
        """提取 Revert 信息，供自修复与符号执行使用"""
        lines = error_log.splitlines() if error_log else []

        reason = ''
        for line in lines:
            if 'revert' in line.lower() or 'panic' in line.lower() or 'Error(' in line:
                reason = line.strip()
                break

        # 常见形态: [FAIL: Transfer failed], revert: xxx
        m = re.search(r"\[FAIL:\s*([^\]]+)\]", error_log or '')
        if m and not reason:
            reason = m.group(1).strip()

        return {
            'reason': reason or 'unknown_revert',
            'snippet': '\n'.join(lines[-40:])
        }

    def run_symbolic_fallback(self, poa_path: Path, vulnerability: Dict, contract_address: str, revert_info: Dict) -> Dict:
        """PoA 失败后的符号执行回退（Halmos/HEVM）"""
        out = {
            'ran': False,
            'tool': None,
            'success': False,
            'solver_hints': {}
        }

        # 1) Halmos
        try:
            cmd = ['halmos', '--help']
            probe = subprocess.run(cmd, capture_output=True, text=True, timeout=8)
            if probe.returncode == 0:
                out['ran'] = True
                out['tool'] = 'halmos'
                # 轻量执行：不强绑参数，避免环境差异导致直接崩
                run = subprocess.run(
                    ['halmos'],
                    capture_output=True,
                    text=True,
                    timeout=25,
                    cwd=poa_path.parent.parent
                )
                text = (run.stdout or '') + '\n' + (run.stderr or '')
                out['success'] = run.returncode == 0
                out['raw'] = text[:2000]
                # 粗提取可能输入值
                out['solver_hints'] = self._extract_solver_hints(text)
                return out
        except Exception:
            pass

        # 2) HEVM
        try:
            cmd = ['hevm', '--help']
            probe = subprocess.run(cmd, capture_output=True, text=True, timeout=8)
            if probe.returncode == 0:
                out['ran'] = True
                out['tool'] = 'hevm'
                run = subprocess.run(
                    ['hevm', 'symbolic'],
                    capture_output=True,
                    text=True,
                    timeout=25,
                    cwd=poa_path.parent.parent
                )
                text = (run.stdout or '') + '\n' + (run.stderr or '')
                out['success'] = run.returncode == 0
                out['raw'] = text[:2000]
                out['solver_hints'] = self._extract_solver_hints(text)
                return out
        except Exception:
            pass

        # 3) 没有符号执行器时，给保守兜底 hints
        out['solver_hints'] = {
            'maxReentrancy': 5,
            'attackAmountWei': '1000000000000000000',
            'seedBalanceWei': '100000000000000000000'
        }
        out['raw'] = f"symbolic_unavailable; revert={revert_info.get('reason', '')}"
        return out

    def _extract_solver_hints(self, text: str) -> Dict:
        """从符号执行输出中提取可用于修补 PoA 的参数"""
        hints = {}
        if not text:
            return hints

        # 通用数字提取（保守）
        nums = re.findall(r"\b([0-9]{4,})\b", text)
        if nums:
            hints['candidate_numbers'] = nums[:6]

        # 关键字映射
        if 'reentr' in text.lower():
            hints['maxReentrancy'] = 3
        if 'gas' in text.lower():
            hints['attackAmountWei'] = '500000000000000000'  # 0.5 ether

        return hints

    def self_debug_and_retry(self, poa_path: Path, error_log: str, vulnerability: Dict, contract_address: str, solver_hints: Optional[Dict] = None) -> Optional[Path]:
        """自修复：错误日志 + 可选符号执行 hints 回传 122B"""
        if not self.model_client:
            log.warning("122B 客户端未初始化，无法自修复")
            return None

        log.info("🔧 开始自修复流程...")
        revert_info = self.extract_revert_info(error_log)

        prompt = f"""你是智能合约安全专家。之前生成的 PoA 脚本测试失败，请根据 Revert 日志修复。

## 原始漏洞信息
- 合约地址: {contract_address}
- 漏洞类型: {vulnerability.get('type', 'unknown')}
- 漏洞描述: {vulnerability.get('description', '')}

## Revert 信息
- reason: {revert_info.get('reason', 'unknown')}
- snippet:
```
{revert_info.get('snippet', '')[:1500]}
```

## 全量失败日志
```
{error_log[:2000]}
```

## 符号执行建议输入（如有）
```json
{json.dumps(solver_hints or {}, ensure_ascii=False, indent=2)}
```

## 修复要求
1. 若是 gas/递归问题，限制重入深度 3~5
2. 若是余额问题，加入 target.balance >= attackAmount 判断
3. 强制包含 vm.deal(attacker, 100 ether)
4. 可选加入 vm.recordLogs() 与重入深度统计
5. 若有 solver_hints，优先采用其数值

请输出完整 Solidity 代码块。
"""

        try:
            response = self.model_client.chat(prompt, max_tokens=4000, temperature=0.3)

            # 提取修复后的代码
            if '```solidity' in response:
                start = response.find('```solidity') + 11
                end = response.find('```', start)
                fixed_code = response[start:end].strip()
            elif '```' in response:
                start = response.find('```') + 3
                end = response.find('```', start)
                fixed_code = response[start:end].strip()
            else:
                log.error("未能提取修复后的代码")
                return None

            fixed_path = poa_path.with_name(poa_path.stem + '_fixed.t.sol')
            fixed_path.write_text(fixed_code, encoding='utf-8')

            log.info(f"✅ 修复后的 PoA 已保存: {fixed_path}")
            return fixed_path

        except Exception as e:
            log.error(f"自修复失败: {e}")
            return None

    def validate_poa(self, poa_path: Path, vulnerability: Dict, contract_address: str, block_number: Optional[int] = None) -> Dict:
        """完整验证流程：Gas 预估 -> Forge -> 符号回退 -> 自修复重试"""
        log.info(f"🎯 开始验证 PoA: {poa_path}")

        result = {
            'status': 'UNVERIFIED',
            'poa_path': str(poa_path),
            'contract_address': contract_address,
            'vulnerability': vulnerability,
            'attempts': 0,
            'verified': False,
        }

        # 0. Gas 预估
        gas_est = self.estimate_gas_before_test(poa_path)
        result['gas_estimate'] = gas_est

        # 1. 启动影子分叉
        if not self.start_shadow_fork(block_number):
            result['status'] = 'VALIDATION_FAILED'
            result['error'] = 'Anvil 启动失败'
            return result

        try:
            current_path = poa_path

            # 2. 尝试测试（最多重试2次）
            for attempt in range(self.max_retry + 1):
                result['attempts'] = attempt + 1
                result['status'] = 'VALIDATING'

                log.info(f"🔍 第 {attempt + 1} 次验证...")

                success, test_result = self.compile_and_test(current_path)

                if success:
                    result['status'] = 'VERIFIED_SUCCESS'
                    result['verified'] = True
                    result['profit'] = test_result.get('profit', 0)
                    result['gas_used'] = test_result.get('gas_used', 0)
                    result['logs'] = test_result.get('logs', [])
                    log.info(f"✅ 验证成功！利润: {result['profit']} BNB")
                    break

                error_log = test_result.get('error', test_result.get('raw_output', ''))
                revert_info = self.extract_revert_info(error_log)
                result['last_revert'] = revert_info

                # 先走符号执行回退（Halmos/HEVM）
                symbolic = self.run_symbolic_fallback(current_path, vulnerability, contract_address, revert_info)
                result['symbolic'] = symbolic

                if attempt < self.max_retry:
                    log.warning("⚠️ 验证失败，尝试神经符号自修复...")
                    fixed_path = self.self_debug_and_retry(
                        current_path,
                        error_log,
                        vulnerability,
                        contract_address,
                        solver_hints=symbolic.get('solver_hints', {})
                    )

                    if fixed_path:
                        current_path = fixed_path
                        continue

                result['status'] = 'VALIDATION_FAILED'
                result['error'] = error_log[:500]
                log.error(f"❌ 验证失败: {result['error']}")
                break

        finally:
            self.stop_shadow_fork()

        return result


def main():
    """测试验证器"""
    import argparse
    
    parser = argparse.ArgumentParser(description="PoA 验证器")
    parser.add_argument("--poa", required=True, help="PoA 脚本路径")
    parser.add_argument("--address", required=True, help="合约地址")
    parser.add_argument("--block", type=int, help="区块号")
    
    args = parser.parse_args()
    
    logging.basicConfig(level=logging.INFO)
    
    validator = PoAValidator()
    
    poa_path = Path(args.poa)
    vulnerability = {
        'type': 'test',
        'severity': 'critical',
        'description': '测试漏洞',
    }
    
    result = validator.validate_poa(poa_path, vulnerability, args.address, args.block)
    
    print("\n" + "="*60)
    print("验证结果")
    print("="*60)
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
