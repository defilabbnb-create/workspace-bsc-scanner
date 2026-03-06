"""LLM 智能分析器 - Prompt 优化 + 思维链"""
import json
import logging
from typing import Dict, List, Optional
from dataclasses import dataclass

log = logging.getLogger(__name__)


@dataclass
class AnalysisStep:
    """分析步骤"""
    step: str
    reasoning: str
    findings: List[str]
    confidence: float


class LLMAnalyzer:
    """基于本地 122B 模型的智能合约分析器"""
    
    def __init__(self, model_client):
        """
        Args:
            model_client: 统一模型客户端（支持 generate 方法和智能路由）
        """
        self.model = model_client
        self.system_prompt = self._build_system_prompt()
    
    def _build_system_prompt(self) -> str:
        """构建系统提示词"""
        return """你是一个专业的智能合约安全审计专家，专注于 BSC/EVM 链上的合约分析。

你的核心能力：
1. 识别常见漏洞（重入、整数溢出、权限问题）
2. 检测蜜罐特征（隐藏税收、交易限制、黑名单）
3. 评估中心化风险（owner 权限、可暂停、可升级）
4. 分析代币经济学（mint 权限、销毁机制、流动性锁定）

分析原则：
- 数据驱动，基于代码事实
- 风险优先，宁可误报不可漏报
- 结论先行，证据跟上
- 量化评分，便于排序

输出格式：严格 JSON，便于程序解析"""
    
    def analyze_contract(
        self, 
        source_code: str,
        static_findings: List[Dict],
        contract_info: Dict
    ) -> Dict:
        """
        完整的合约分析流程（思维链）
        
        Args:
            source_code: 合约源码
            static_findings: 静态分析发现的问题
            contract_info: 合约基本信息（地址、名称、编译器版本等）
        
        Returns:
            分析结果字典
        """
        log.info(f"开始 LLM 分析: {contract_info.get('name', 'Unknown')}")
        
        # 步骤1：代码结构理解
        step1 = self._step1_understand_structure(source_code, contract_info)
        
        # 步骤2：安全风险识别
        step2 = self._step2_identify_risks(source_code, static_findings, step1)
        
        # 步骤3：蜜罐特征检测
        step3 = self._step3_detect_honeypot(source_code, step1, step2)
        
        # 步骤4：综合评分
        step4 = self._step4_final_score(step1, step2, step3)
        
        return {
            "steps": [step1, step2, step3, step4],
            "final_score": step4.get("score", 0),
            "risk_level": step4.get("risk_level", "unknown"),
            "summary": step4.get("summary", ""),
            "recommendations": step4.get("recommendations", [])
        }
    
    def _step1_understand_structure(self, source: str, info: Dict) -> Dict:
        """步骤1：理解合约结构"""
        prompt = f"""# 任务：分析智能合约的代码结构

## 合约信息
- 名称: {info.get('name', 'Unknown')}
- 地址: {info.get('address', 'Unknown')}
- 编译器: {info.get('compiler', 'Unknown')}

## 源代码（前2000字符）
```solidity
{source[:2000]}
```

## 分析要求
请识别以下内容：
1. 合约类型（ERC20/ERC721/DEX/其他）
2. 继承关系（继承了哪些标准合约）
3. 关键函数列表（transfer/mint/burn/swap等）
4. 权限控制机制（owner/role/modifier）
5. 外部依赖（调用了哪些外部合约）

## 输出格式（JSON）
{{
  "contract_type": "ERC20",
  "inherits": ["Ownable", "ERC20"],
  "key_functions": ["transfer", "mint", "setFee"],
  "access_control": {{"type": "Ownable", "modifiers": ["onlyOwner"]}},
  "external_calls": ["UniswapV2Router", "PancakeRouter"],
  "confidence": 0.9
}}

请输出 JSON："""
        
        try:
            response = self.model.generate(
                prompt,
                system=self.system_prompt,
                task_type="contract_analysis",  # 指定任务类型，路由到 122B
                max_tokens=800,
                temperature=0.3  # 低温度，更确定性
            )
            result = self._parse_json_response(response)
            log.info(f"步骤1完成: {result.get('contract_type', 'Unknown')}")
            return result
        except Exception as e:
            log.error(f"步骤1失败: {e}")
            return {"error": str(e), "confidence": 0}
    
    def _step2_identify_risks(
        self, 
        source: str, 
        static_findings: List[Dict],
        step1_result: Dict
    ) -> Dict:
        """步骤2：识别安全风险"""
        
        # 提取高危发现
        critical_findings = [
            f for f in static_findings 
            if f.get('severity') in ['critical', 'high']
        ][:10]  # 最多10个
        
        findings_text = "\n".join([
            f"- {f['rule_id']}: {f['description']} (行{f['line']})"
            for f in critical_findings
        ])
        
        prompt = f"""# 任务：识别智能合约的安全风险

## 上下文
合约类型: {step1_result.get('contract_type', 'Unknown')}
关键函数: {', '.join(step1_result.get('key_functions', []))}

## 静态分析发现的问题
{findings_text if findings_text else "无高危问题"}

## 源代码片段（关键部分）
```solidity
{self._extract_key_code(source, step1_result)}
```

## 分析要求
针对以下风险类别，逐一评估：
1. **重入攻击**: 外部调用后是否修改状态？
2. **权限滥用**: owner 权限是否过大？是否可以任意操作用户资产？
3. **整数问题**: 是否使用 SafeMath？是否有溢出风险？
4. **拒绝服务**: 是否有循环/递归可能导致 gas 耗尽？
5. **逻辑漏洞**: 业务逻辑是否有明显缺陷？

## 输出格式（JSON）
{{
  "risks": [
    {{
      "category": "权限滥用",
      "severity": "high",
      "description": "owner 可以无限 mint 代币",
      "evidence": "function mint(address to, uint256 amount) public onlyOwner",
      "impact": "可能导致代币价值归零",
      "confidence": 0.95
    }}
  ],
  "overall_risk": "high",
  "confidence": 0.9
}}

请输出 JSON："""
        
        try:
            response = self.model.generate(
                prompt,
                system=self.system_prompt,
                task_type="contract_analysis",
                max_tokens=1200,
                temperature=0.4
            )
            result = self._parse_json_response(response)
            log.info(f"步骤2完成: 发现 {len(result.get('risks', []))} 个风险")
            return result
        except Exception as e:
            log.error(f"步骤2失败: {e}")
            return {"error": str(e), "risks": [], "confidence": 0}
    
    def _step3_detect_honeypot(
        self,
        source: str,
        step1_result: Dict,
        step2_result: Dict
    ) -> Dict:
        """步骤3：检测蜜罐特征"""
        
        prompt = f"""# 任务：检测智能合约的蜜罐特征

## 上下文
合约类型: {step1_result.get('contract_type', 'Unknown')}
已发现风险: {len(step2_result.get('risks', []))} 个

## 蜜罐特征清单
请检查以下特征是否存在：

1. **隐藏税收**
   - 是否有 _fee/_tax/_slippage 变量？
   - 买卖税是否不对称（卖出税远高于买入）？
   - 税收是否可被 owner 随意修改？

2. **交易限制**
   - 是否有 maxTxAmount/maxWallet 限制？
   - 是否有 tradingEnabled 开关？
   - 是否有时间锁（cooldown）？

3. **黑名单机制**
   - 是否有 blacklist 映射？
   - 被拉黑用户是否无法卖出？
   - owner 是否可以任意拉黑地址？

4. **流动性陷阱**
   - LP 代币是否锁定？
   - owner 是否可以移除流动性？
   - 是否有反 MEV 机制（可能阻止正常交易）？

## 源代码（关键部分）
```solidity
{self._extract_transfer_logic(source)}
```

## 输出格式（JSON）
{{
  "honeypot_features": [
    {{
      "feature": "隐藏税收",
      "detected": true,
      "severity": "critical",
      "details": "卖出税 20%，且可被 owner 随时修改至 99%",
      "evidence": "uint256 public sellTax = 20; function setSellTax(uint256 _tax) public onlyOwner",
      "confidence": 0.98
    }}
  ],
  "is_honeypot": true,
  "honeypot_score": 85,
  "confidence": 0.95
}}

请输出 JSON："""
        
        try:
            response = self.model.generate(
                prompt,
                system=self.system_prompt,
                task_type="contract_analysis",
                max_tokens=1200,
                temperature=0.3
            )
            result = self._parse_json_response(response)
            log.info(f"步骤3完成: 蜜罐评分 {result.get('honeypot_score', 0)}")
            return result
        except Exception as e:
            log.error(f"步骤3失败: {e}")
            return {"error": str(e), "is_honeypot": False, "confidence": 0}
    
    def _step4_final_score(
        self,
        step1: Dict,
        step2: Dict,
        step3: Dict
    ) -> Dict:
        """步骤4：综合评分"""
        
        prompt = f"""# 任务：综合评估智能合约风险

## 分析结果汇总

### 合约结构
- 类型: {step1.get('contract_type', 'Unknown')}
- 置信度: {step1.get('confidence', 0):.2f}

### 安全风险
- 风险数量: {len(step2.get('risks', []))}
- 整体风险: {step2.get('overall_risk', 'unknown')}
- 置信度: {step2.get('confidence', 0):.2f}

### 蜜罐检测
- 是否蜜罐: {step3.get('is_honeypot', False)}
- 蜜罐评分: {step3.get('honeypot_score', 0)}
- 置信度: {step3.get('confidence', 0):.2f}

## 评分要求
综合以上信息，给出最终评分（0-100）：
- 0-20: 极高风险（确定蜜罐/严重漏洞）
- 21-40: 高风险（疑似蜜罐/多个高危问题）
- 41-60: 中风险（存在中危问题/权限集中）
- 61-80: 低风险（轻微问题/标准合约）
- 81-100: 安全（无明显问题）

## 输出格式（JSON）
{{
  "score": 25,
  "risk_level": "high",
  "summary": "该合约存在严重的权限滥用问题，owner 可以无限 mint 代币且可以任意修改卖出税至 99%，强烈建议避免交易。",
  "key_risks": [
    "owner 可无限增发",
    "卖出税可被修改至 99%",
    "存在黑名单机制"
  ],
  "recommendations": [
    "等待项目方放弃 owner 权限",
    "确认流动性是否锁定",
    "小额测试卖出是否正常"
  ],
  "confidence": 0.92
}}

请输出 JSON："""
        
        try:
            response = self.model.generate(
                prompt,
                system=self.system_prompt,
                task_type="contract_analysis",
                max_tokens=800,
                temperature=0.5  # 稍高温度，生成更自然的总结
            )
            result = self._parse_json_response(response)
            log.info(f"步骤4完成: 最终评分 {result.get('score', 0)}")
            return result
        except Exception as e:
            log.error(f"步骤4失败: {e}")
            return {"error": str(e), "score": 50, "confidence": 0}
    
    def _extract_key_code(self, source: str, step1: Dict) -> str:
        """提取关键代码片段"""
        # 简单实现：提取包含关键函数的代码
        key_funcs = step1.get('key_functions', [])
        lines = source.split('\n')
        
        extracted = []
        for i, line in enumerate(lines):
            for func in key_funcs:
                if f"function {func}" in line:
                    # 提取函数及其前后5行
                    start = max(0, i - 2)
                    end = min(len(lines), i + 15)
                    extracted.append('\n'.join(lines[start:end]))
                    break
        
        result = '\n\n...\n\n'.join(extracted[:5])  # 最多5个函数
        return result[:1500]  # 限制长度
    
    def _extract_transfer_logic(self, source: str) -> str:
        """提取 transfer 相关逻辑"""
        lines = source.split('\n')
        extracted = []
        
        keywords = ['transfer', '_transfer', 'transferFrom', 'fee', 'tax', 'blacklist']
        for i, line in enumerate(lines):
            if any(kw in line.lower() for kw in keywords):
                start = max(0, i - 3)
                end = min(len(lines), i + 10)
                extracted.append('\n'.join(lines[start:end]))
        
        result = '\n\n...\n\n'.join(extracted[:3])
        return result[:1500]
    
    def _parse_json_response(self, response: str) -> Dict:
        """解析 JSON 响应"""
        # 尝试提取 JSON（可能被包裹在 markdown 代码块中）
        import re
        
        # 移除可能的 markdown 代码块标记
        response = re.sub(r'```json\s*', '', response)
        response = re.sub(r'```\s*$', '', response)
        response = response.strip()
        
        try:
            return json.loads(response)
        except json.JSONDecodeError as e:
            log.warning(f"JSON 解析失败: {e}")
            # 尝试提取第一个 JSON 对象
            match = re.search(r'\{.*\}', response, re.DOTALL)
            if match:
                try:
                    return json.loads(match.group(0))
                except:
                    pass
            
            return {"error": "JSON 解析失败", "raw_response": response[:500]}


# 使用示例
if __name__ == "__main__":
    # 模拟模型客户端
    class MockModel:
        def generate(self, prompt, system="", max_tokens=1000, temperature=0.7):
            return '{"contract_type": "ERC20", "confidence": 0.9}'
    
    analyzer = LLMAnalyzer(MockModel())
    
    result = analyzer.analyze_contract(
        source_code="contract Token { ... }",
        static_findings=[],
        contract_info={"name": "TestToken", "address": "0x123"}
    )
    
    print(json.dumps(result, indent=2, ensure_ascii=False))
