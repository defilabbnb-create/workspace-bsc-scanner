#!/usr/bin/env python3
"""全网优质代码收集器 + 自动转训练 QA 对

数据源:
1. GitHub 热门安全审计/扫描器项目
2. Solidity 漏洞示例库
3. Python 工程最佳实践
4. 公开审计报告
5. HuggingFace 代码数据集

用法:
  python3 scrape_and_train.py github     # 从 GitHub 拉优质代码
  python3 scrape_and_train.py vulns      # 拉漏洞示例 + 修复对
  python3 scrape_and_train.py audits     # 拉公开审计报告
  python3 scrape_and_train.py convert    # 把收集的代码转成 QA 训练对
  python3 scrape_and_train.py all        # 全部执行
  python3 scrape_and_train.py stats      # 统计
"""
import json
import os
import subprocess
import re
from pathlib import Path
from datetime import datetime

BASE = Path(__file__).parent
RAW_DIR = BASE / "raw"          # 原始代码
QA_DIR = BASE / "data"          # 训练数据
RAW_DIR.mkdir(exist_ok=True)
QA_DIR.mkdir(exist_ok=True)

def fetch(url: str, dest: Path, timeout: int = 15) -> bool:
    if dest.exists() and dest.stat().st_size > 50:
        return True
    try:
        r = subprocess.run(
            ["curl", "-sL", "--max-time", str(timeout), url],
            capture_output=True, text=True, timeout=timeout + 5
        )
        if r.returncode == 0 and len(r.stdout) > 50:
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(r.stdout, encoding="utf-8")
            return True
    except Exception as e:
        print(f"  ❌ {url}: {e}")
    return False

# ============================================================
# GitHub 优质项目代码
# ============================================================
GITHUB_SOURCES = {
    # --- 安全检测工具源码（学写检测器）---
    "slither": [
        ("detectors/reentrancy/reentrancy_eth.py", "crytic/slither/master/slither/detectors/reentrancy/reentrancy_eth.py"),
        ("detectors/reentrancy/reentrancy_no_eth.py", "crytic/slither/master/slither/detectors/reentrancy/reentrancy_no_eth.py"),
        ("detectors/attributes/incorrect_solc.py", "crytic/slither/master/slither/detectors/attributes/incorrect_solc.py"),
        ("detectors/statements/tx_origin.py", "crytic/slither/master/slither/detectors/statements/tx_origin.py"),
        ("detectors/shadowing/state.py", "crytic/slither/master/slither/detectors/shadowing/state.py"),
        ("detectors/variables/uninitialized_state.py", "crytic/slither/master/slither/detectors/variables/uninitialized_state_variables.py"),
        ("detectors/operations/low_level_calls.py", "crytic/slither/master/slither/detectors/operations/low_level_calls.py"),
        ("detectors/operations/unchecked_low_level.py", "crytic/slither/master/slither/detectors/operations/unchecked_low_level_return_values.py"),
    ],
    "mythril": [
        ("modules/ether_thief.py", "Consensys/mythril/develop/mythril/analysis/module/modules/ether_thief.py"),
        ("modules/suicide.py", "Consensys/mythril/develop/mythril/analysis/module/modules/suicide.py"),
        ("modules/unchecked_retval.py", "Consensys/mythril/develop/mythril/analysis/module/modules/unchecked_retval.py"),
        ("modules/integer.py", "Consensys/mythril/develop/mythril/analysis/module/modules/integer.py"),
        ("modules/delegatecall.py", "Consensys/mythril/develop/mythril/analysis/module/modules/delegatecall.py"),
    ],
    "aderyn": [
        ("detectors/high/mod.rs", "Cyfrin/aderyn/dev/aderyn_core/src/detect/high/mod.rs"),
    ],

    # --- 标准合约（审计目标参考）---
    "openzeppelin": [
        ("ERC20.sol", "OpenZeppelin/openzeppelin-contracts/master/contracts/token/ERC20/ERC20.sol"),
        ("ERC721.sol", "OpenZeppelin/openzeppelin-contracts/master/contracts/token/ERC721/ERC721.sol"),
        ("Ownable.sol", "OpenZeppelin/openzeppelin-contracts/master/contracts/access/Ownable.sol"),
        ("ReentrancyGuard.sol", "OpenZeppelin/openzeppelin-contracts/master/contracts/utils/ReentrancyGuard.sol"),
        ("Pausable.sol", "OpenZeppelin/openzeppelin-contracts/master/contracts/utils/Pausable.sol"),
        ("AccessControl.sol", "OpenZeppelin/openzeppelin-contracts/master/contracts/access/AccessControl.sol"),
        ("SafeERC20.sol", "OpenZeppelin/openzeppelin-contracts/master/contracts/token/ERC20/utils/SafeERC20.sol"),
        ("TransparentUpgradeableProxy.sol", "OpenZeppelin/openzeppelin-contracts/master/contracts/proxy/transparent/TransparentUpgradeableProxy.sol"),
    ],

    # --- Python 异步/网络最佳实践 ---
    "python-patterns": [
        ("aiohttp_client.py", "aio-libs/aiohttp/master/aiohttp/client.py"),
        ("websockets_client.py", "python-websockets/websockets/main/src/websockets/legacy/client.py"),
    ],
}

# ============================================================
# 漏洞示例 + 修复对
# ============================================================
VULN_SOURCES = {
    "not-so-smart-contracts": [
        ("reentrancy.sol", "crytic/not-so-smart-contracts/master/reentrancy/Reentrancy.sol"),
        ("integer_overflow.sol", "crytic/not-so-smart-contracts/master/integer_overflow/integer_overflow_1.sol"),
        ("dos_auction.sol", "crytic/not-so-smart-contracts/master/denial_of_service/auction.sol"),
        ("race_condition.sol", "crytic/not-so-smart-contracts/master/race_condition/race_condition.sol"),
        ("unchecked_external.sol", "crytic/not-so-smart-contracts/master/unchecked_external_call/KotET_source_code/KingOfTheEtherThrone.sol"),
    ],
    "damn-vulnerable-defi-v4": [
        ("UnstoppableVault.sol", "tinchoabbate/damn-vulnerable-defi/v4.0.0/src/unstoppable/UnstoppableVault.sol"),
        ("NaiveReceiverPool.sol", "tinchoabbate/damn-vulnerable-defi/v4.0.0/src/naive-receiver/NaiveReceiverPool.sol"),
        ("SideEntranceLenderPool.sol", "tinchoabbate/damn-vulnerable-defi/v4.0.0/src/side-entrance/SideEntranceLenderPool.sol"),
        ("TrusterLenderPool.sol", "tinchoabbate/damn-vulnerable-defi/v4.0.0/src/truster/TrusterLenderPool.sol"),
        ("TheRewarderPool.sol", "tinchoabbate/damn-vulnerable-defi/v4.0.0/src/the-rewarder/TheRewarderDistributor.sol"),
    ],
    "solidity-by-example-hacks": [
        ("reentrancy_attack.sol", "solidity-by-example/solidity-by-example.github.io/gh-pages/contracts/src/hacks/re-entrancy/ReEntrancy.sol"),
        ("overflow.sol", "solidity-by-example/solidity-by-example.github.io/gh-pages/contracts/src/hacks/overflow/Overflow.sol"),
        ("selfdestruct.sol", "solidity-by-example/solidity-by-example.github.io/gh-pages/contracts/src/hacks/self-destruct/SelfDestruct.sol"),
        ("tx_origin.sol", "solidity-by-example/solidity-by-example.github.io/gh-pages/contracts/src/hacks/phishing-with-tx-origin/TxOrigin.sol"),
        ("delegatecall.sol", "solidity-by-example/solidity-by-example.github.io/gh-pages/contracts/src/hacks/delegatecall/DelegateCall.sol"),
    ],
    "swcregistry": [
        ("SWC-101-overflow.sol", "SmartContractSecurity/SWC-registry/master/test_cases/integer_overflow_and_underflow/overflow_simple_add/overflow_simple_add.sol"),
        ("SWC-107-reentrancy.sol", "SmartContractSecurity/SWC-registry/master/test_cases/reentrancy/simple_dao/simple_dao.sol"),
        ("SWC-104-unchecked.sol", "SmartContractSecurity/SWC-registry/master/test_cases/unchecked_return_value/return_value/return_value.sol"),
        ("SWC-106-unprotected.sol", "SmartContractSecurity/SWC-registry/master/test_cases/unprotected_selfdestruct/simple_suicide/simple_suicide.sol"),
    ],
}

GH_RAW = "https://raw.githubusercontent.com/"

def cmd_github():
    print("📦 从 GitHub 拉取优质项目代码...\n")
    total, ok = 0, 0
    for project, files in GITHUB_SOURCES.items():
        proj_dir = RAW_DIR / "github" / project
        print(f"  🔹 {project}")
        for local_name, gh_path in files:
            total += 1
            dest = proj_dir / local_name
            if fetch(GH_RAW + gh_path, dest):
                ok += 1
                print(f"    ✅ {local_name}")
            else:
                print(f"    ❌ {local_name}")
    print(f"\n📊 GitHub: {ok}/{total}")

def cmd_vulns():
    print("🔓 从漏洞库拉取示例...\n")
    total, ok = 0, 0
    for project, files in VULN_SOURCES.items():
        proj_dir = RAW_DIR / "vulns" / project
        print(f"  🔹 {project}")
        for local_name, gh_path in files:
            total += 1
            dest = proj_dir / local_name
            if fetch(GH_RAW + gh_path, dest):
                ok += 1
                print(f"    ✅ {local_name}")
            else:
                print(f"    ❌ {local_name}")
    print(f"\n📊 漏洞库: {ok}/{total}")

def cmd_audits():
    """拉取公开审计报告摘要"""
    print("📋 拉取公开审计报告...\n")
    audit_dir = RAW_DIR / "audits"
    audit_dir.mkdir(parents=True, exist_ok=True)

    # Trail of Bits 公开审计
    audits = [
        ("uniswap-v3.md", "Uniswap/v3-core/main/audits/tob/audit.md"),
        ("compound-v2.pdf.txt", "trailofbits/publications/master/reviews/compound-3.pdf"),  # 可能拉不到
    ]
    for name, path in audits:
        dest = audit_dir / name
        if fetch(GH_RAW + path, dest):
            print(f"  ✅ {name}")
        else:
            print(f"  ⏭️  {name} (不可用)")

    # 用 SWC Registry 的描述作为审计知识
    swc_url = "https://raw.githubusercontent.com/SmartContractSecurity/SWC-registry/master/entries"
    for swc_id in range(100, 137):
        dest = audit_dir / f"SWC-{swc_id}.md"
        if fetch(f"{swc_url}/SWC-{swc_id}.md", dest):
            print(f"  ✅ SWC-{swc_id}")

def cmd_convert():
    """把收集的代码转成 QA 训练对"""
    print("🔄 转换为训练 QA 对...\n")
    pairs = []

    # 1. Python 检测器 → "写一个XXX检测器"
    for f in (RAW_DIR / "github").rglob("*.py"):
        code = f.read_text(encoding="utf-8", errors="ignore")
        if len(code) < 200 or len(code) > 15000:
            continue
        # 从文件名和注释提取功能描述
        desc = _extract_desc(code, f.name)
        pairs.append({
            "messages": [
                {"role": "system", "content": "你是一个专注于智能合约安全的 Python 开发者。"},
                {"role": "user", "content": f"参考业界最佳实践，写一个 {desc}"},
                {"role": "assistant", "content": f"```python\n{code}\n```"},
            ]
        })

    # 2. 漏洞合约 → "这个合约有什么安全问题？"
    for f in (RAW_DIR / "vulns").rglob("*.sol"):
        code = f.read_text(encoding="utf-8", errors="ignore")
        if len(code) < 100 or len(code) > 10000:
            continue
        vuln_type = _guess_vuln_type(f.name, code)
        pairs.append({
            "messages": [
                {"role": "system", "content": "你是资深 EVM 智能合约安全审计专家。"},
                {"role": "user", "content": f"审计以下 Solidity 合约的安全漏洞：\n```solidity\n{code}\n```"},
                {"role": "assistant", "content": _make_audit_response(vuln_type, f.name)},
            ]
        })

    # 3. OpenZeppelin 标准合约 → "这是安全的实现吗？"
    for f in (RAW_DIR / "github" / "openzeppelin").rglob("*.sol"):
        code = f.read_text(encoding="utf-8", errors="ignore")
        if len(code) < 200:
            continue
        pairs.append({
            "messages": [
                {"role": "system", "content": "你是资深 EVM 智能合约安全审计专家。"},
                {"role": "user", "content": f"审计以下 OpenZeppelin 标准合约：\n```solidity\n{code}\n```"},
                {"role": "assistant", "content": f"这是 OpenZeppelin 的 {f.stem} 标准实现，经过广泛审计和实战验证。\n\n安全特点：\n- 遵循 checks-effects-interactions 模式\n- 使用 internal 函数控制访问\n- 事件日志完整\n- 无已知漏洞\n\n风险评估: LOW (0-10分)"},
            ]
        })

    # 4. SWC 注册表 → 漏洞知识 QA
    for f in (RAW_DIR / "audits").glob("SWC-*.md"):
        content = f.read_text(encoding="utf-8", errors="ignore")
        if len(content) < 100:
            continue
        swc_id = f.stem
        pairs.append({
            "messages": [
                {"role": "system", "content": "你是智能合约安全专家。"},
                {"role": "user", "content": f"解释 {swc_id} 漏洞类型，包括描述、影响和修复建议。"},
                {"role": "assistant", "content": content[:3000]},
            ]
        })

    # 写出
    output = QA_DIR / "train.jsonl"
    with open(output, "w", encoding="utf-8") as f:
        for p in pairs:
            f.write(json.dumps(p, ensure_ascii=False) + "\n")

    print(f"✅ 生成 {len(pairs)} 条训练对 → {output}")
    print(f"   Python 检测器: {sum(1 for p in pairs if 'Python' in p['messages'][0]['content'])}")
    print(f"   漏洞审计: {sum(1 for p in pairs if '审计' in p['messages'][1]['content'])}")
    print(f"   SWC 知识: {sum(1 for p in pairs if 'SWC' in p['messages'][1]['content'])}")


def _extract_desc(code: str, filename: str) -> str:
    """从代码注释提取功能描述"""
    for line in code.split("\n")[:10]:
        line = line.strip().strip("#").strip('"').strip()
        if len(line) > 20 and not line.startswith("import"):
            return line
    return filename.replace(".py", "").replace("_", " ") + " 检测模块"


def _guess_vuln_type(filename: str, code: str) -> str:
    """从文件名猜测漏洞类型"""
    name = filename.lower()
    if "reentran" in name or "reentran" in code.lower()[:500]:
        return "reentrancy"
    if "overflow" in name or "underflow" in name:
        return "integer_overflow"
    if "delegatecall" in name:
        return "delegatecall"
    if "selfdestruct" in name or "suicide" in name:
        return "selfdestruct"
    if "tx_origin" in name or "txorigin" in name:
        return "tx_origin_phishing"
    if "unchecked" in name:
        return "unchecked_return"
    if "dos" in name or "auction" in name:
        return "denial_of_service"
    return "unknown_vulnerability"


def _make_audit_response(vuln_type: str, filename: str) -> str:
    """生成审计响应"""
    vuln_map = {
        "reentrancy": ("CRITICAL", "重入漏洞", "外部调用前未更新状态变量，攻击者可通过回调函数重复提取资金", "使用 checks-effects-interactions 模式，或 OpenZeppelin ReentrancyGuard"),
        "integer_overflow": ("HIGH", "整数溢出", "算术运算未检查溢出，可能导致余额异常", "使用 Solidity >=0.8（内置溢出检查）或 SafeMath"),
        "delegatecall": ("HIGH", "不安全的 delegatecall", "delegatecall 到不可信地址可能导致存储被篡改", "限制 delegatecall 目标地址，使用代理模式时确保 storage layout 一致"),
        "selfdestruct": ("HIGH", "不受保护的 selfdestruct", "任何人可调用 selfdestruct 销毁合约", "添加 onlyOwner 修饰符，或移除 selfdestruct"),
        "tx_origin_phishing": ("MEDIUM", "tx.origin 钓鱼", "使用 tx.origin 做身份验证，可被中间合约欺骗", "使用 msg.sender 替代 tx.origin"),
        "unchecked_return": ("MEDIUM", "未检查返回值", "外部调用返回值未检查，失败时静默继续", "使用 require() 检查返回值，或使用 SafeERC20"),
        "denial_of_service": ("MEDIUM", "拒绝服务", "循环中的外部调用可能被恶意合约阻塞", "使用 pull 模式替代 push 模式"),
    }
    info = vuln_map.get(vuln_type, ("MEDIUM", "未知漏洞", "需要进一步分析", "请人工审查"))
    return json.dumps([{
        "rule_id": vuln_type,
        "severity": info[0].lower(),
        "description": f"{info[1]}: {info[2]}",
        "recommendation": info[3],
        "confidence": "high"
    }], ensure_ascii=False, indent=2)


def cmd_stats():
    total_files, total_bytes = 0, 0
    for d in ["github", "vulns", "audits"]:
        p = RAW_DIR / d
        if not p.exists():
            continue
        files = list(p.rglob("*"))
        files = [f for f in files if f.is_file()]
        size = sum(f.stat().st_size for f in files)
        total_files += len(files)
        total_bytes += size
        print(f"  {d}: {len(files)} 文件, {size:,} bytes")

    train = QA_DIR / "train.jsonl"
    if train.exists():
        lines = sum(1 for _ in open(train))
        print(f"\n  训练数据: {lines} 条 QA 对, {train.stat().st_size:,} bytes")

    print(f"\n总计原始数据: {total_files} 文件, {total_bytes/1024:.0f} KB")


def cmd_all():
    cmd_github()
    print()
    cmd_vulns()
    print()
    cmd_audits()
    print()
    cmd_convert()


if __name__ == "__main__":
    import sys
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"
    cmds = {"github": cmd_github, "vulns": cmd_vulns, "audits": cmd_audits,
            "convert": cmd_convert, "stats": cmd_stats, "all": cmd_all}
    if cmd in cmds:
        cmds[cmd]()
    else:
        print(f"用法: {sys.argv[0]} {'|'.join(cmds)}")
