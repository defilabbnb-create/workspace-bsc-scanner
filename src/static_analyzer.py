"""静态分析 - Slither 集成 + 自定义规则"""
import json
import logging
import subprocess
import tempfile
import re
from pathlib import Path
from .config import Config

log = logging.getLogger(__name__)

# 高危函数签名模式
DANGEROUS_PATTERNS = {
    "reentrancy": {
        "pattern": r"\.call\{value:",
        "severity": "critical",
        "desc": "外部调用后修改状态变量，可能存在重入攻击"
    },
    "delegatecall": {
        "pattern": r"\.delegatecall\(",
        "severity": "critical",
        "desc": "delegatecall 可能导致存储槽冲突或恶意代码执行"
    },
    "selfdestruct": {
        "pattern": r"selfdestruct\(|suicide\(",
        "severity": "high",
        "desc": "合约可被销毁，资金可能丢失"
    },
    "tx_origin": {
        "pattern": r"tx\.origin",
        "severity": "high",
        "desc": "tx.origin 用于鉴权容易被钓鱼攻击绕过"
    },
    "unchecked_transfer": {
        "pattern": r"\.transfer\(|\.send\(",
        "severity": "medium",
        "desc": "transfer/send 有 2300 gas 限制，可能导致转账失败"
    },
    "arbitrary_send": {
        "pattern": r"\.call\{value:\s*\w+\}\(",
        "severity": "high",
        "desc": "任意地址发送 ETH/BNB，检查是否有权限控制"
    },
    "block_timestamp": {
        "pattern": r"block\.timestamp",
        "severity": "low",
        "desc": "block.timestamp 可被矿工小幅操纵"
    },
}

# 权限相关模式
ACCESS_PATTERNS = {
    "no_access_control": {
        "pattern": r"function\s+\w+\s*\([^)]*\)\s+(public|external)\s+[^{]*\{",
        "severity": "medium",
        "desc": "公开函数可能缺少访问控制（需人工确认是否有 modifier）",
        "check_negative": ["onlyOwner", "onlyRole", "onlyAdmin", "require(msg.sender", "_checkOwner"],
    },
    "owner_privilege": {
        "pattern": r"onlyOwner|owner\(\)|_owner",
        "severity": "informational",
        "desc": "存在 owner 权限，检查是否过度集中"
    },
    "mint_function": {
        "pattern": r"function\s+mint\s*\(",
        "severity": "high",
        "desc": "存在 mint 函数，可能无限增发"
    },
    "blacklist": {
        "pattern": r"blacklist|isBlacklisted|_blacklist",
        "severity": "high",
        "desc": "存在黑名单机制，可冻结用户资产"
    },
    "pause": {
        "pattern": r"function\s+pause|whenNotPaused|_pause\(\)",
        "severity": "medium",
        "desc": "合约可暂停，存在中心化风险"
    },
}

# 蜜罐模式
HONEYPOT_PATTERNS = {
    "hidden_fee": {
        "pattern": r"_fee|_tax|_slippage|takeFee",
        "severity": "high",
        "desc": "存在隐藏手续费/税收机制"
    },
    "max_tx": {
        "pattern": r"_maxTxAmount|maxTransactionAmount",
        "severity": "medium",
        "desc": "存在最大交易限制"
    },
    "anti_whale": {
        "pattern": r"_maxWalletSize|maxWallet|antiWhale",
        "severity": "medium",
        "desc": "存在反鲸鱼机制，可能限制卖出"
    },
    "trading_enabled": {
        "pattern": r"tradingEnabled|tradingOpen|swapEnabled",
        "severity": "high",
        "desc": "交易开关可被 owner 控制"
    },
}


class StaticAnalyzer:
    def __init__(self):
        self.all_patterns = {}
        self.all_patterns.update(DANGEROUS_PATTERNS)
        self.all_patterns.update(ACCESS_PATTERNS)
        self.all_patterns.update(HONEYPOT_PATTERNS)
    
    def analyze_source(self, source: str, contract_name: str = "") -> list[dict]:
        """对源码做模式匹配分析"""
        findings = []
        lines = source.split("\n")
        
        for rule_id, rule in self.all_patterns.items():
            neg_patterns = rule.get("check_negative", [])
            for i, line in enumerate(lines, 1):
                if re.search(rule["pattern"], line):
                    # 如果有反向检查，同行或相邻行包含则跳过
                    if neg_patterns:
                        context = "\n".join(lines[max(0, i-2):min(len(lines), i+3)])
                        if any(neg in context for neg in neg_patterns):
                            continue
                    findings.append({
                        "rule_id": rule_id,
                        "severity": rule["severity"],
                        "description": rule["desc"],
                        "line": i,
                        "code": line.strip(),
                        "contract": contract_name,
                    })
        
        # 去重：同规则只保留前 5 个
        seen = {}
        deduped = []
        for f in findings:
            key = f["rule_id"]
            seen[key] = seen.get(key, 0) + 1
            if seen[key] <= 5:
                deduped.append(f)
            elif seen[key] == 6:
                f["code"] = "... (更多匹配已省略)"
                deduped.append(f)
        
        return deduped
    
    def run_slither(self, source: str, compiler: str = "") -> list[dict]:
        """调用 Slither 做深度静态分析"""
        findings = []
        with tempfile.TemporaryDirectory() as tmpdir:
            sol_path = Path(tmpdir) / "contract.sol"
            sol_path.write_text(source)
            
            try:
                cmd = ["slither", str(sol_path), "--json", "-"]
                if compiler:
                    ver = re.search(r"v?(\d+\.\d+\.\d+)", compiler)
                    if ver:
                        cmd.extend(["--solc-select", ver.group(1)])
                
                result = subprocess.run(
                    cmd, capture_output=True, text=True,
                    timeout=Config.STATIC_TIMEOUT, cwd=tmpdir
                )
                
                if result.stdout:
                    data = json.loads(result.stdout)
                    for det in data.get("results", {}).get("detectors", []):
                        findings.append({
                            "rule_id": "slither_" + det.get("check", "unknown"),
                            "severity": self._map_slither_severity(det.get("impact", "")),
                            "description": det.get("description", ""),
                            "line": det.get("first_markdown_element", ""),
                            "code": "",
                            "contract": det.get("elements", [{}])[0].get("name", "") if det.get("elements") else "",
                        })
            except subprocess.TimeoutExpired:
                log.warning("Slither timeout (>%ds)", Config.STATIC_TIMEOUT)
            except FileNotFoundError:
                log.info("Slither not installed, skipping")
            except Exception as e:
                log.warning("Slither error: %s", e)
        
        return findings
    
    def _map_slither_severity(self, impact: str) -> str:
        mapping = {
            "High": "critical",
            "Medium": "high",
            "Low": "medium",
            "Informational": "informational",
            "Optimization": "informational",
        }
        return mapping.get(impact, "medium")
    
    def analyze(self, source: str, contract_name: str = "", compiler: str = "") -> list[dict]:
        """综合分析：模式匹配 + Slither"""
        findings = self.analyze_source(source, contract_name)
        slither_findings = self.run_slither(source, compiler)
        findings.extend(slither_findings)
        
        # 按严重级别排序
        sev_order = Config.SEVERITY
        findings.sort(key=lambda x: sev_order.get(x["severity"], 0), reverse=True)
        
        return findings
