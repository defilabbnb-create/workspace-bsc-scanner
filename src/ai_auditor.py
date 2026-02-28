"""AI 智能审计 - 调用本地 LLM 做深度合约分析"""
import json
import logging
import requests
from .config import Config

log = logging.getLogger(__name__)

AUDIT_PROMPT = """你是资深 EVM 智能合约安全审计专家。请对以下 BSC 合约做全面安全审计。

## 必查漏洞清单（按严重性排序）

### CRITICAL
- **Reentrancy**: 外部调用前未更新状态，跨函数重入，read-only reentrancy
- **Bad Access Control**: 缺少 onlyOwner/权限检查，tx.origin 鉴权，未保护的初始化函数
- **Proxy Insecurities**: 未初始化的代理，storage 冲突，delegatecall 到不可信地址

### HIGH
- **Unchecked Returns**: 未检查 transfer/send/call 返回值，低级调用无 require
- **Oracle Manipulation**: 单一价格源，可被闪电贷操纵的 TWAP，过期价格
- **Logic Errors**: 条件判断反转，状态机跳跃，边界条件遗漏

### MEDIUM
- **Arithmetic Errors**: Solidity <0.8 无 SafeMath，类型转换截断，除零
- **Precision Errors**: 先除后乘精度丢失，小数位不匹配，舍入方向错误
- **Slippage**: 无滑点保护的 swap，deadline 设为 block.timestamp（无效）

### LOW
- **Unbounded Loops**: 遍历无上限数组，gas 耗尽风险

## 输出要求
输出 JSON 数组，每个 finding:
```json
[{
  "rule_id": "reentrancy|precision_errors|arithmetic_errors|bad_access_control|logic_errors|unchecked_returns|proxy_insecurities|slippage|unbounded_loops|oracle_manipulation",
  "severity": "critical|high|medium|low|informational",
  "location": "函数名或代码位置",
  "description": "具体问题描述，引用相关代码",
  "recommendation": "修复建议",
  "confidence": "high|medium|low"
}]
```

规则：
- 只报告你确信存在的问题，不要猜测
- 每个 finding 必须引用具体代码位置
- 没有发现则输出 []
- 只输出 JSON，不要其他文字

## 合约代码
```solidity
{source}
```"""

BYTECODE_PROMPT = """你是资深 EVM 智能合约安全审计专家。以下合约未验证源码，只有字节码。

## 关键 opcode 含义
- SELFDESTRUCT (0xFF): 合约自毁，资金可被转走 → HIGH 风险
- DELEGATECALL (0xF4): 委托调用，可能被劫持执行逻辑 → HIGH 风险
- CREATE2 (0xF5): 可预测地址创建合约，可能用于地址碰撞攻击
- CALLCODE (0xF2): 已废弃的委托调用，比 DELEGATECALL 更危险
- SSTORE 后紧跟 CALL: 可能的重入模式
- 大量 JUMPI: 复杂条件分支，可能隐藏后门

## 蜜罐特征
- 限制 transfer/approve 的隐藏条件
- 黑名单/白名单机制
- 动态修改交易税
- 只允许特定地址卖出

## 字节码
{bytecode}

输出 JSON 数组，每个 finding 包含 rule_id/severity/description/recommendation/confidence。
只输出 JSON。"""

# severity 到风险分数的映射
SEVERITY_SCORES = {
    "critical": 25,
    "high": 15,
    "medium": 8,
    "low": 3,
    "informational": 1,
}


class AIAuditor:
    def __init__(self, base_url: str | None = None, model: str | None = None):
        self.base_url = base_url or Config.LLM_BASE_URL
        self.model = model or Config.LLM_MODEL
        self.session = requests.Session()

    def _call_llm(self, prompt: str, max_tokens: int | None = None) -> str:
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
            log.error("LLM 调用失败: %s", e)
            return "[]"

    def _parse_findings(self, response: str) -> list[dict]:
        text = response.strip()
        # 提取 JSON（兼容 markdown code block）
        if "```json" in text:
            text = text.split("```json")[1].split("```")[0]
        elif "```" in text:
            text = text.split("```")[1].split("```")[0]

        try:
            findings = json.loads(text.strip())
            if not isinstance(findings, list):
                return []
        except json.JSONDecodeError:
            log.warning("LLM 返回非 JSON: %s", text[:200])
            return []

        result = []
        for f in findings:
            confidence = f.get("confidence", "medium").lower()
            if confidence == "low":
                continue
            severity = f.get("severity", "medium").lower()
            result.append({
                "rule_id": f.get("rule_id", "ai_unknown").lower().replace(" ", "_"),
                "severity": severity,
                "description": f.get("description", ""),
                "line": str(f.get("location", "")),
                "code": "",
                "contract": "",
                "recommendation": f.get("recommendation", ""),
                "confidence": confidence,
                "source": "ai_audit",
                "risk_score": SEVERITY_SCORES.get(severity, 5),
            })
        return result

    def audit_source(self, source: str) -> list[dict]:
        if len(source) > 8000:
            source = source[:8000] + "\n// ... (truncated)"
            log.info("源码截断至 8000 字符")
        prompt = AUDIT_PROMPT.replace("{source}", source)
        response = self._call_llm(prompt)
        return self._parse_findings(response)

    def audit_bytecode(self, bytecode: str) -> list[dict]:
        if len(bytecode) > 6000:
            bytecode = bytecode[:6000] + "..."
        prompt = BYTECODE_PROMPT.replace("{bytecode}", bytecode)
        response = self._call_llm(prompt)
        return self._parse_findings(response)

    def get_risk_score(self, findings: list[dict]) -> int:
        """从 findings 计算总风险分"""
        return min(100, sum(f.get("risk_score", 5) for f in findings))
