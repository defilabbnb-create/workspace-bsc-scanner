"""AI 智能审计 - 调用本地 LLM 做深度合约分析"""
import json
import logging
import requests
from .config import Config

log = logging.getLogger(__name__)

# 优化后的 AUDIT_PROMPT（增强版）
AUDIT_PROMPT = """你是智能合约安全专家。分析以下 Solidity 合约，找出安全漏洞。

## 重点检查（按优先级）

### 1. 重入攻击 (CRITICAL)
- 外部调用（call/transfer/send）后才更新状态变量
- 示例：先 call 后 balance = 0

### 2. 权限控制 (HIGH)
- 关键函数缺少 onlyOwner 或 modifier
- 任何人都可以调用的敏感函数（setOwner, withdraw, mint 等）
- 使用 tx.origin 做权限检查

### 3. 未检查返回值 (HIGH)
- call/transfer/send 未检查返回值
- 低级调用无 require

### 4. 整数问题 (MEDIUM)
- Solidity <0.8 无 SafeMath
- 除零、溢出、精度丢失

### 5. 逻辑错误 (MEDIUM)
- 条件判断错误
- 状态机问题

## 合约代码
```solidity
{source}
```

## 输出格式
找到问题输出 JSON 数组，没有问题输出 []：
```json
[{{
  "rule_id": "reentrancy|bad_access_control|unchecked_returns|arithmetic_errors|logic_errors",
  "severity": "critical|high|medium|low",
  "location": "函数名",
  "description": "问题描述（引用具体代码）",
  "recommendation": "修复建议",
  "confidence": "high|medium|low"
}}]
```

**重要**：
- 权限控制问题：如果函数修改关键状态（owner, balance, mint）但没有 modifier，必须报告
- 只输出 JSON，不要其他内容

只输出 JSON。"""

BYTECODE_PROMPT = """分析以下智能合约字节码，识别潜在风险。

## 关键特征
- SELFDESTRUCT (0xFF): 合约可自毁 → HIGH
- DELEGATECALL (0xF4): 委托调用风险 → HIGH
- SSTORE + CALL: 可能的重入 → CRITICAL

## 字节码
{bytecode}

输出 JSON 数组（格式同上），只输出 JSON。"""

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

        # 修复常见的 JSON 格式问题
        # 1. 替换未转义的引号（在 description 中）
        # 例如：call{value: amount}("") → call{value: amount}(\\"\\")
        import re
        text = re.sub(r'(\{[^}]*\})\(""\)', r'\1(\\"\\")' , text)
        
        try:
            findings = json.loads(text.strip())
            if not isinstance(findings, list):
                return []
        except json.JSONDecodeError as e:
            log.warning("LLM 返回非 JSON: %s (错误: %s)", text[:200], e)
            # 尝试修复常见问题
            try:
                # 移除可能的前缀/后缀
                if text.startswith('[') and text.endswith(']'):
                    findings = json.loads(text)
                else:
                    return []
            except:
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
