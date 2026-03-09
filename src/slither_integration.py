"""
Slither 集成 - 增强静态分析
"""
import logging
import subprocess
import json
import tempfile
import shutil
import sys
from pathlib import Path
from typing import Dict, List

log = logging.getLogger(__name__)


def _resolve_slither_cmd() -> list[str]:
    """优先使用 venv 内 slither，可回退到 PATH，再回退到 python -m slither。"""
    slither_path = shutil.which('slither')
    if slither_path:
        return [slither_path]

    venv_slither = Path(sys.executable).with_name('slither')
    if venv_slither.exists():
        return [str(venv_slither)]

    return [sys.executable, '-m', 'slither']


class SlitherAnalyzer:
    """Slither 静态分析器"""
    
    def __init__(self):
        self.cmd = _resolve_slither_cmd()
        self.available = self._check_slither()
    
    def _check_slither(self) -> bool:
        """检查 Slither 是否可用"""
        try:
            result = subprocess.run(
                [*self.cmd, '--version'],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                log.info("✅ Slither 可用")
                return True
        except Exception as e:
            log.warning(f"⚠️ Slither 不可用: {e}")
        return False
    
    def analyze_source(self, source_code: str, contract_name: str = "") -> List[Dict]:
        """分析源代码"""
        if not self.available:
            return []
        
        findings = []
        temp_path = None
        
        try:
            # 创建临时文件
            with tempfile.NamedTemporaryFile(
                mode='w',
                suffix='.sol',
                delete=False
            ) as f:
                f.write(source_code)
                temp_path = f.name
            
            # 运行 Slither
            result = subprocess.run(
                [
                    *self.cmd,
                    temp_path,
                    '--json', '-',
                    '--exclude-dependencies',
                    '--exclude-informational',
                    '--exclude-optimization'
                ],
                capture_output=True,
                text=True,
                timeout=60
            )
            
            # 解析结果
            if result.stdout:
                try:
                    data = json.loads(result.stdout)
                    findings = self._parse_slither_output(data)
                except json.JSONDecodeError:
                    log.warning("Slither JSON 解析失败")
            
        except subprocess.TimeoutExpired:
            log.warning("Slither 分析超时")
        except Exception as e:
            log.error(f"Slither 分析失败: {e}")
        finally:
            if temp_path:
                Path(temp_path).unlink(missing_ok=True)
        
        return findings
    
    def _parse_slither_output(self, data: Dict) -> List[Dict]:
        """解析 Slither 输出"""
        findings = []
        
        for detector_result in data.get('results', {}).get('detectors', []):
            severity_map = {
                'High': 'critical',
                'Medium': 'high',
                'Low': 'medium',
                'Informational': 'low'
            }
            
            finding = {
                'rule_id': f"slither_{detector_result.get('check', 'unknown')}",
                'severity': severity_map.get(
                    detector_result.get('impact', 'Low'),
                    'medium'
                ),
                'description': detector_result.get('description', ''),
                'line': str(detector_result.get('first_markdown_element', '')),
                'code': '',
                'recommendation': detector_result.get('markdown', ''),
                'source': 'slither'
            }
            
            findings.append(finding)
        
        return findings
    
    def analyze_bytecode(self, bytecode: str) -> List[Dict]:
        """分析字节码（Slither 不直接支持，返回空）"""
        return []


# 集成到现有 scanner
def enhance_scanner_with_slither():
    """增强 Scanner 类"""
    from src.scanner import Scanner
    
    # 添加 Slither 分析器
    Scanner._slither = SlitherAnalyzer()
    
    # 保存原始 scan 方法
    original_scan = Scanner.scan
    
    def enhanced_scan(self, address: str, use_ai: bool = True, save: bool = True) -> dict:
        """增强版扫描（集成 Slither）"""
        # 调用原始扫描
        report = original_scan(self, address, use_ai, save)
        
        # 如果有源码，运行 Slither
        if report.get('source_code') and self._slither.available:
            log.info("  🔍 运行 Slither 分析...")
            slither_findings = self._slither.analyze_source(
                report['source_code'],
                report.get('contract_name', '')
            )
            
            if slither_findings:
                # 合并发现
                report['findings'].extend(slither_findings)
                report['total_findings'] = len(report['findings'])
                
                # 重新计算风险评分
                critical = sum(1 for f in report['findings'] if f['severity'] == 'critical')
                high = sum(1 for f in report['findings'] if f['severity'] == 'high')
                medium = sum(1 for f in report['findings'] if f['severity'] == 'medium')
                
                report['risk_score'] = min(100, critical * 30 + high * 15 + medium * 5)
                
                log.info(f"  ✅ Slither 发现 {len(slither_findings)} 个问题")
        
        return report
    
    # 替换方法
    Scanner.scan = enhanced_scan
    
    log.info("✅ Scanner 已增强（Slither 集成）")
