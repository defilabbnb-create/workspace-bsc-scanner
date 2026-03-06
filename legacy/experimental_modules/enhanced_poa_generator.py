"""
增强 PoA 生成器 - 自动修复循环
"""
import logging
import asyncio
from pathlib import Path
from typing import Dict, Optional, List
import subprocess

log = logging.getLogger(__name__)


class EnhancedPoAGenerator:
    """增强版 PoA 生成器（自动修复循环）"""
    
    def __init__(self, model_client, max_retries=5):
        self.model_client = model_client
        self.max_retries = max_retries
        self.validator = None  # 延迟导入
    
    async def generate_with_auto_repair(
        self,
        vulnerability: Dict,
        contract_address: str,
        bytecode: str
    ) -> Optional[Path]:
        """生成 PoA 并自动修复"""
        
        # 延迟导入避免循环依赖
        if not self.validator:
            from src.validator import PoAValidator
            self.validator = PoAValidator(self.model_client)
        
        log.info(f"🔧 开始 PoA 生成（最多 {self.max_retries} 次尝试）")
        
        # 1. 生成初始 PoA
        poa_path = await self._generate_initial_poa(
            vulnerability,
            contract_address,
            bytecode
        )
        
        if not poa_path:
            log.error("❌ 初始 PoA 生成失败")
            return None
        
        # 2. 自动修复循环
        for attempt in range(self.max_retries):
            log.info(f"🔍 验证尝试 {attempt + 1}/{self.max_retries}")
            
            # 验证 PoA
            result = self.validator.validate_poa(
                poa_path,
                vulnerability,
                contract_address
            )
            
            if result.get('verified'):
                log.info(f"✅ PoA 验证成功（第 {attempt + 1} 次尝试）")
                return poa_path
            
            # 提取失败原因
            error_log = result.get('error', '')
            revert_info = result.get('last_revert', {})
            symbolic_hints = result.get('symbolic', {}).get('solver_hints', {})
            
            log.warning(f"⚠️ 验证失败: {revert_info.get('reason', 'unknown')}")
            
            if attempt < self.max_retries - 1:
                # 自动修复
                poa_path = await self._auto_repair(
                    poa_path,
                    error_log,
                    revert_info,
                    symbolic_hints,
                    vulnerability,
                    contract_address
                )
                
                if not poa_path:
                    log.error("❌ 自动修复失败")
                    break
        
        log.error(f"❌ PoA 验证失败（{self.max_retries} 次尝试后）")
        return None
    
    async def _generate_initial_poa(
        self,
        vulnerability: Dict,
        contract_address: str,
        bytecode: str
    ) -> Optional[Path]:
        """生成初始 PoA"""
        try:
            from src.dapp_analyzer import DecompilerEngine
            
            engine = DecompilerEngine(self.model_client)
            poa_path = engine.auto_generate_poa(
                vulnerability,
                contract_address,
                bytecode
            )
            
            return poa_path
        except Exception as e:
            log.error(f"初始 PoA 生成失败: {e}")
            return None
    
    async def _auto_repair(
        self,
        poa_path: Path,
        error_log: str,
        revert_info: Dict,
        symbolic_hints: Dict,
        vulnerability: Dict,
        contract_address: str
    ) -> Optional[Path]:
        """自动修复 PoA"""
        
        prompt = f"""你是智能合约安全专家。PoA 验证失败，请修复。

## 失败信息
- Revert 原因: {revert_info.get('reason', 'unknown')}
- 错误日志:
```
{error_log[:1500]}
```

## 符号执行建议
```json
{symbolic_hints}
```

## 原始漏洞
- 类型: {vulnerability.get('type', 'unknown')}
- 描述: {vulnerability.get('description', '')}

## 修复策略
1. 分析 revert 原因（余额不足/权限/gas/逻辑错误）
2. 应用符号执行建议的参数
3. 添加必要的前置条件（vm.deal/vm.prank）
4. 限制重入深度（3-5 层）
5. 添加断言验证攻击成功

## 要求
- 输出完整的 Solidity 代码
- 必须包含 testExploit() 函数
- 添加详细注释说明修复点

只输出代码，不要解释。
"""
        
        try:
            response = self.model_client.chat(prompt, max_tokens=4000, temperature=0.3)
            
            # 提取代码
            if '```solidity' in response:
                start = response.find('```solidity') + 11
                end = response.find('```', start)
                fixed_code = response[start:end].strip()
            elif '```' in response:
                start = response.find('```') + 3
                end = response.find('```', start)
                fixed_code = response[start:end].strip()
            else:
                log.error("无法提取修复后的代码")
                return None
            
            # 保存修复后的代码
            fixed_path = poa_path.with_name(
                poa_path.stem + f'_repair_{len(list(poa_path.parent.glob(poa_path.stem + "_repair_*")))}.t.sol'
            )
            fixed_path.write_text(fixed_code, encoding='utf-8')
            
            log.info(f"✅ 修复后的 PoA: {fixed_path}")
            return fixed_path
            
        except Exception as e:
            log.error(f"自动修复失败: {e}")
            return None
    
    async def fuzz_test(self, poa_path: Path, iterations: int = 100) -> Dict:
        """Fuzzing 测试（如果 Echidna 可用）"""
        try:
            result = subprocess.run(
                ['echidna', str(poa_path), '--test-limit', str(iterations)],
                capture_output=True,
                text=True,
                timeout=60
            )
            
            return {
                'success': result.returncode == 0,
                'output': result.stdout,
                'errors': result.stderr
            }
        except FileNotFoundError:
            log.debug("Echidna 不可用，跳过 fuzzing")
            return {'success': False, 'reason': 'echidna_not_found'}
        except Exception as e:
            log.warning(f"Fuzzing 失败: {e}")
            return {'success': False, 'error': str(e)}
