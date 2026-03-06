"""
并行反编译器 - asyncio.gather 并行执行
"""
import asyncio
import logging
from typing import Dict, List, Optional
import subprocess
import tempfile
from pathlib import Path

log = logging.getLogger(__name__)


class ParallelDecompiler:
    """并行反编译器 - 同时运行多个反编译器"""
    
    def __init__(self, timeout: int = 30):
        self.timeout = timeout
        self.decompilers = ['panoramix', 'heimdall']  # 可扩展
    
    async def decompile_all(self, bytecode: str) -> Dict:
        """
        并行运行所有反编译器
        
        Returns:
            {
                'success': bool,
                'results': {
                    'panoramix': {...},
                    'heimdall': {...},
                },
                'best_result': str,  # 最佳反编译结果
                'consensus_score': float  # 一致性评分
            }
        """
        
        # 并行执行所有反编译器
        tasks = {
            'panoramix': self._run_panoramix(bytecode),
            'heimdall': self._run_heimdall(bytecode),
        }
        
        log.info(f"🔄 并行反编译: {len(tasks)} 个反编译器")
        
        # asyncio.gather 并行执行
        results = await asyncio.gather(
            *tasks.values(),
            return_exceptions=True
        )
        
        # 整理结果
        decompiler_results = {}
        for name, result in zip(tasks.keys(), results):
            if isinstance(result, Exception):
                log.debug(f"{name} 失败: {result}")
                decompiler_results[name] = {
                    'success': False,
                    'error': str(result)
                }
            else:
                decompiler_results[name] = result
        
        # 选择最佳结果（投票机制）
        best_result = self._select_best_result(decompiler_results)
        
        # 计算一致性评分
        consensus_score = self._calculate_consensus(decompiler_results)
        
        return {
            'success': best_result is not None,
            'results': decompiler_results,
            'best_result': best_result,
            'consensus_score': consensus_score
        }
    
    async def _run_panoramix(self, bytecode: str) -> Dict:
        """运行 Panoramix"""
        try:
            # 创建临时文件
            with tempfile.NamedTemporaryFile(mode='w', suffix='.bin', delete=False) as f:
                f.write(bytecode)
                temp_path = f.name
            
            # 异步执行
            proc = await asyncio.create_subprocess_exec(
                'panoramix', temp_path,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            try:
                stdout, stderr = await asyncio.wait_for(
                    proc.communicate(),
                    timeout=self.timeout
                )
                
                # 清理临时文件
                Path(temp_path).unlink(missing_ok=True)
                
                if proc.returncode == 0:
                    pseudocode = stdout.decode('utf-8', errors='ignore')
                    return {
                        'success': True,
                        'pseudocode': pseudocode,
                        'length': len(pseudocode),
                        'quality_score': self._assess_quality(pseudocode)
                    }
                else:
                    return {
                        'success': False,
                        'error': stderr.decode('utf-8', errors='ignore')
                    }
                    
            except asyncio.TimeoutError:
                proc.kill()
                return {'success': False, 'error': 'Timeout'}
                
        except FileNotFoundError:
            return {'success': False, 'error': 'Panoramix not installed'}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    async def _run_heimdall(self, bytecode: str) -> Dict:
        """运行 Heimdall"""
        try:
            with tempfile.NamedTemporaryFile(mode='w', suffix='.bin', delete=False) as f:
                f.write(bytecode)
                temp_path = f.name
            
            proc = await asyncio.create_subprocess_exec(
                'heimdall', 'decompile', temp_path,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            try:
                stdout, stderr = await asyncio.wait_for(
                    proc.communicate(),
                    timeout=self.timeout
                )
                
                Path(temp_path).unlink(missing_ok=True)
                
                if proc.returncode == 0:
                    pseudocode = stdout.decode('utf-8', errors='ignore')
                    return {
                        'success': True,
                        'pseudocode': pseudocode,
                        'length': len(pseudocode),
                        'quality_score': self._assess_quality(pseudocode)
                    }
                else:
                    return {
                        'success': False,
                        'error': stderr.decode('utf-8', errors='ignore')
                    }
                    
            except asyncio.TimeoutError:
                proc.kill()
                return {'success': False, 'error': 'Timeout'}
                
        except FileNotFoundError:
            return {'success': False, 'error': 'Heimdall not installed'}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def _assess_quality(self, pseudocode: str) -> float:
        """评估反编译质量（0-1）"""
        if not pseudocode:
            return 0.0
        
        score = 0.0
        
        # 长度评分（更长通常更详细）
        if len(pseudocode) > 1000:
            score += 0.3
        elif len(pseudocode) > 500:
            score += 0.2
        
        # 关键字评分
        keywords = ['function', 'if', 'return', 'require', 'storage', 'mapping']
        keyword_count = sum(1 for kw in keywords if kw in pseudocode.lower())
        score += min(0.4, keyword_count * 0.1)
        
        # 结构评分（是否有明显的函数结构）
        if 'function' in pseudocode.lower():
            score += 0.3
        
        return min(1.0, score)
    
    def _select_best_result(self, results: Dict) -> Optional[str]:
        """选择最佳反编译结果（投票机制）"""
        candidates = []
        
        for name, result in results.items():
            if result.get('success'):
                quality = result.get('quality_score', 0)
                length = result.get('length', 0)
                pseudocode = result.get('pseudocode', '')
                
                # 综合评分
                score = quality * 0.7 + min(1.0, length / 5000) * 0.3
                
                candidates.append({
                    'name': name,
                    'pseudocode': pseudocode,
                    'score': score
                })
        
        if not candidates:
            return None
        
        # 选择得分最高的
        best = max(candidates, key=lambda x: x['score'])
        log.info(f"✅ 最佳反编译器: {best['name']} (评分: {best['score']:.2f})")
        
        return best['pseudocode']
    
    def _calculate_consensus(self, results: Dict) -> float:
        """计算一致性评分（多个反编译器结果的相似度）"""
        successful = [r for r in results.values() if r.get('success')]
        
        if len(successful) < 2:
            return 0.0
        
        # 简化版：比较长度相似度
        lengths = [r.get('length', 0) for r in successful]
        avg_length = sum(lengths) / len(lengths)
        
        variance = sum((l - avg_length) ** 2 for l in lengths) / len(lengths)
        std_dev = variance ** 0.5
        
        # 标准差越小，一致性越高
        if avg_length == 0:
            return 0.0
        
        consistency = 1.0 - min(1.0, std_dev / avg_length)
        
        return consistency
