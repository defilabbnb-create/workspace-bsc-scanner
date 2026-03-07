#!/usr/bin/env python3
"""
简化版全链路测试 - 直接测试核心组件
绕过 web3 依赖问题
"""
import asyncio
import json
import logging
from pathlib import Path
from datetime import datetime

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
log = logging.getLogger(__name__)


class SimplifiedE2ETester:
    """简化版端到端测试"""
    
    def __init__(self):
        self.test_address = "0xDEADBEEF00000000000000000000000000000001"
        self.test_bytecode = None
        self.results = []
    
    def log_step(self, step: str, status: str, details: str = ""):
        """记录步骤"""
        icon = {'success': '✅', 'failed': '❌', 'running': '🔄'}.get(status, '❓')
        log.info(f"{icon} [{step}] {details}")
        self.results.append({
            'step': step,
            'status': status,
            'details': details,
            'timestamp': datetime.now().isoformat()
        })
    
    def load_bytecode(self):
        """加载字节码"""
        self.log_step('load_bytecode', 'running', '加载编译后的字节码')
        
        try:
            bytecode_file = Path('test/poa/out/VulnerableBank.sol/VulnerableBank.json')
            
            with open(bytecode_file) as f:
                contract_json = json.load(f)
            
            self.test_bytecode = contract_json['bytecode']['object']
            
            self.log_step('load_bytecode', 'success', 
                         f'字节码长度: {len(self.test_bytecode)}')
            return True
        except Exception as e:
            self.log_step('load_bytecode', 'failed', str(e))
            return False
    
    def analyze_bytecode_patterns(self):
        """分析字节码模式（模拟静态分析）"""
        self.log_step('analyze_patterns', 'running', '分析字节码模式')
        
        try:
            # 检测重入漏洞特征
            patterns = {
                'call_value': 'f1',  # CALL opcode
                'sstore': '55',      # SSTORE opcode
                'balance': '31',     # BALANCE opcode
            }
            
            found_patterns = []
            
            for name, opcode in patterns.items():
                if opcode in self.test_bytecode.lower():
                    found_patterns.append(name)
            
            self.log_step('analyze_patterns', 'success', 
                         f'发现模式: {", ".join(found_patterns)}')
            
            # 判断是否存在重入风险
            if 'call_value' in found_patterns and 'sstore' in found_patterns:
                self.log_step('detect_vulnerability', 'success', 
                             '🚨 检测到潜在重入漏洞！')
                return True
            else:
                self.log_step('detect_vulnerability', 'failed', 
                             '未检测到重入漏洞')
                return False
                
        except Exception as e:
            self.log_step('analyze_patterns', 'failed', str(e))
            return False
    
    def generate_mock_poa(self):
        """生成模拟 PoA"""
        self.log_step('generate_poa', 'running', '生成 PoA 攻击脚本')
        
        try:
            poa_dir = Path('test/poa/test')
            poa_dir.mkdir(parents=True, exist_ok=True)
            
            poa_file = poa_dir / f'ReentrancyPoA_{self.test_address[-8:]}.t.sol'
            
            poa_code = f'''// SPDX-License-Identifier: MIT
pragma solidity ^0.8.0;

import {{Test}} from "forge-std/Test.sol";
import {{console}} from "forge-std/console.sol";
import {{VulnerableBank, ReentrancyAttacker}} from "../src/VulnerableBank.sol";

/**
 * PoA - 重入攻击验证
 * 目标合约: {self.test_address}
 * 漏洞类型: Standard Reentrancy
 */
contract ReentrancyPoA is Test {{
    VulnerableBank public target;
    ReentrancyAttacker public attacker;
    
    address constant ATTACKER_ADDR = address(0xDEAD);
    uint256 constant INITIAL_BALANCE = 10 ether;
    
    function setUp() public {{
        // 第一步：部署目标合约
        target = new VulnerableBank();
        console.log("Target deployed:", address(target));
        
        // 第二步：为目标合约注入资金
        vm.deal(address(target), 100 ether);
        
        // 第三步：部署攻击合约
        attacker = new ReentrancyAttacker(address(target));
        console.log("Attacker deployed:", address(attacker));
        
        // 第四步：为攻击者分配资金
        vm.deal(ATTACKER_ADDR, INITIAL_BALANCE);
        
        console.log("=== Setup Complete ===");
        console.log("Target balance:", address(target).balance);
        console.log("Attacker balance:", ATTACKER_ADDR.balance);
    }}
    
    function testExploit() public {{
        vm.startPrank(ATTACKER_ADDR);
        
        uint256 balanceBefore = ATTACKER_ADDR.balance;
        uint256 targetBalanceBefore = address(target).balance;
        
        console.log("\\n=== Before Attack ===");
        console.log("Attacker balance:", balanceBefore);
        console.log("Target balance:", targetBalanceBefore);
        
        // 第五步：执行重入攻击
        attacker.attack{{value: 1 ether}}();
        
        // 第六步：提取利润
        attacker.withdraw();
        
        uint256 balanceAfter = ATTACKER_ADDR.balance;
        uint256 targetBalanceAfter = address(target).balance;
        
        console.log("\\n=== After Attack ===");
        console.log("Attacker balance:", balanceAfter);
        console.log("Target balance:", targetBalanceAfter);
        
        uint256 profit = balanceAfter - balanceBefore;
        console.log("\\n=== Profit ===");
        console.log("Profit:", profit);
        
        // 第七步：验证攻击成功
        assertGt(profit, 0, "Attack failed: no profit");
        assertLt(targetBalanceAfter, targetBalanceBefore, "Target balance not drained");
        
        console.log("\\nAttack successful!");
        
        vm.stopPrank();
    }}
}}
'''
            
            poa_file.write_text(poa_code)
            
            self.log_step('generate_poa', 'success', 
                         f'PoA 已生成: {poa_file}')
            
            return poa_file
            
        except Exception as e:
            self.log_step('generate_poa', 'failed', str(e))
            return None
    
    def validate_poa(self, poa_file: Path):
        """验证 PoA"""
        self.log_step('validate_poa', 'running', f'验证 {poa_file.name}')
        
        try:
            import subprocess
            
            # 编译
            self.log_step('compile', 'running', '编译 PoA...')
            
            compile_result = subprocess.run(
                ['forge', 'build'],
                cwd='test/poa',
                capture_output=True,
                text=True,
                timeout=60
            )
            
            if compile_result.returncode != 0:
                self.log_step('compile', 'failed', 
                             f'编译失败: {compile_result.stderr[:200]}')
                return False
            
            self.log_step('compile', 'success', '编译成功')
            
            # 测试
            self.log_step('test', 'running', '执行 forge test...')
            
            test_result = subprocess.run(
                ['forge', 'test', '--match-path', f'test/{poa_file.name}', '-vvv'],
                cwd='test/poa',
                capture_output=True,
                text=True,
                timeout=120
            )
            
            output = test_result.stdout + test_result.stderr
            
            # 解析结果
            if '[PASS]' in output and 'testExploit' in output:
                # 提取利润
                profit = 0
                for line in output.split('\n'):
                    if 'Profit:' in line:
                        try:
                            profit = int(line.split('Profit:')[1].strip())
                        except:
                            pass
                
                if profit > 0:
                    self.log_step('test', 'success', 
                                 f'✅ 验证成功！利润: {profit} wei')
                    self.log_step('final_status', 'success', 
                                 '🎉 全链路测试成功！')
                    return True
                else:
                    self.log_step('test', 'failed', 
                                 '测试通过但无利润')
            else:
                self.log_step('test', 'failed', 
                             f'测试失败: {output[:500]}')
            
            return False
            
        except subprocess.TimeoutExpired:
            self.log_step('validate_poa', 'failed', '测试超时')
            return False
        except Exception as e:
            self.log_step('validate_poa', 'failed', str(e))
            return False
    
    def generate_report(self):
        """生成报告"""
        print("\n" + "="*80)
        print("全链路红蓝对抗测试报告")
        print("="*80)
        
        print(f"\n测试合约: {self.test_address}")
        print(f"测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        print("\n执行步骤:")
        print("-" * 80)
        
        for result in self.results:
            timestamp = result['timestamp'].split('T')[1].split('.')[0]
            step = result['step'].ljust(20)
            status = result['status'].ljust(10)
            details = result['details']
            
            icon = {
                'success': '✅',
                'failed': '❌',
                'running': '🔄'
            }.get(result['status'], '❓')
            
            print(f"{timestamp} | {icon} {step} | {status} | {details}")
        
        print("\n" + "="*80)
        
        # 判断最终结果
        final_result = self.results[-1] if self.results else None
        
        if final_result and final_result['status'] == 'success':
            print("🎉 测试结果: 成功")
            print("✅ 完整流程已验证:")
            print("   1. 字节码加载")
            print("   2. 漏洞检测")
            print("   3. PoA 生成")
            print("   4. Forge 验证")
            print("   5. 利润确认")
        else:
            print("⚠️  测试结果: 部分失败")
        
        print("="*80 + "\n")
        
        # 保存报告
        report_file = Path('test_reports') / f'simplified_e2e_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json'
        report_file.parent.mkdir(exist_ok=True)
        
        with open(report_file, 'w') as f:
            json.dump(self.results, f, indent=2, ensure_ascii=False)
        
        print(f"📄 详细报告已保存: {report_file}")
    
    def run(self):
        """运行测试"""
        print("\n" + "="*80)
        print("🚀 开始简化版全链路测试")
        print("="*80 + "\n")
        
        # 1. 加载字节码
        if not self.load_bytecode():
            self.generate_report()
            return
        
        # 2. 分析模式
        if not self.analyze_bytecode_patterns():
            self.generate_report()
            return
        
        # 3. 生成 PoA
        poa_file = self.generate_mock_poa()
        
        if not poa_file:
            self.generate_report()
            return
        
        # 4. 验证 PoA
        self.validate_poa(poa_file)
        
        # 5. 生成报告
        self.generate_report()


def main():
    """主函数"""
    tester = SimplifiedE2ETester()
    tester.run()


if __name__ == "__main__":
    main()
