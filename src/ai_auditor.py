"""AI 智能审计 - 调用本地 LLM 做深度合约分析"""
import json
import logging
import requests
from .config import Config

log = logging.getLogger(__name__)

AUDIT_PROMPT = """你是一位资深智能合约安全审计专家，专注 BSC（EVM）链。
请对以下 Solidity 合约进行安全审计，重点关注：

1. 重入攻击（Reentrancy）
2. 访问控制缺陷（Access Control）
3. 闪电贷攻击面（Flash Loan）
4. 整数溢出/下溢
5. 未检查的外部调用
6. 前端运行（Front-running）
7. 蜜罐特征（隐藏税、交易开关、黑名单）
8. 代理合约风险（delegatecall、存储冲突）
9. 价格操纵风险（Oracle 依赖）
10. 资金提取后门

对每个发现，输出 JSON 数组，每项包含：
- type: 漏洞类型
- severity: critical/high/medium/low/informational
- location: 函数名或行号
- description: 详细描述
- recommendation: 修复建议

只输出 JSON 数组，不要其他内容。如果没有发现漏洞，输出空数组 []。

合约代码：
```solidity
{source}
```"""

BYTECODE_PROMPT = """你是一位资深智能合约安全审计专家。
以下是一个 BSC 合约的字节码（未验证源码），请分析可能的安全风险：

1. 识别可疑的函数选择器
2. 检查是否存在 selfdestruct/delegatecall
3. 分析是否有隐藏的 owner 权限
4. 检查是否有蜜罐特征

字节码：
{bytecode}

输出 JSON 数组，每项包含 type/severity/description/recommendation。
只输出 JSON，不要其他内容。"""


class AIAuditor:
    def __init__(self, base_url=None, model=None):
        self.base_url = base_url or Config.LLM_BASE_URL
        self.model = model or Config.LLM_MODEL
        self.session = requests.Session()
    
    def _call_llm(self, prompt: str, max_tokens: int = None) -> str:
        """调用 LLM API"""
        try:
            r = self.session.post(
                f"{self.base_url}/chat/completions",
                json={
                    "model": self.model,
                    "messages": [{"role": "user", "content": prompt}],
                    "max_tokens": max_tokens or Config.LLM_MAX_TOKENS,
                    "temperature": 0.1,
                },
                timeout=120,
            )
            r.raise_for_status()
            return r.json()["choices"][0]["message"]["content"]
        except Exception as e:
            log.error("LLM call failed: %s", e)
            return "[]"
    
    def _parse_findings(self, response: str) -> list[dict]:
        """解析 LLM 返回的 JSON"""
        # 提取 JSON 部分
        text = response.strip()
        if "```json" in text:
            text = text.split("```json")[1].split("```")[0]
        elif "```" in text:
            text = text.split("```")[1].split("```")[0]
        
        try:
            findings = json.loads(text.strip())
            if not isinstance(findings, list):
                return []
            # 标准化字段
            result = []
            for f in findings:
                result.append({
                    "rule_id": "ai_" + f.get("type", "unknown").lower().replace(" ", "_"),
                    "severity": f.get("severity", "medium").lower(),
                    "description": f.get("description", ""),
                    "line": str(f.get("location", "")),
                    "code": "",
                    "contract": "",
                    "recommendation": f.get("recommendation", ""),
                    "source": "ai_audit",
                })
            return result
        except json.JSONDecodeError:
            log.warning("Failed to parse LLM response as JSON")
            return []
    
    def audit_source(self, source: str) -> list[dict]:
        """审计源码"""
        # 源码太长时截断（保留前 8000 字符）
        if len(source) > 8000:
            source = source[:8000] + "\n// ... (truncated)"
            log.info("Source truncated to 8000 chars for LLM")
        
        prompt = AUDIT_PROMPT.replace("{source}", source)
        response = self._call_llm(prompt)
        return self._parse_findings(response)
    
    def audit_bytecode(self, bytecode: str) -> list[dict]:
        """审计字节码（无源码时）"""
        # 字节码截断
        if len(bytecode) > 6000:
            bytecode = bytecode[:6000] + "..."
        
        prompt = BYTECODE_PROMPT.replace("{bytecode}", bytecode)
        response = self._call_llm(prompt)
        return self._parse_findings(response)
