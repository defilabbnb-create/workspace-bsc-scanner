#!/usr/bin/env python3
"""从优质开源项目收集代码示例，作为本地模型的参考和微调数据

用法:
  python3 collect_examples.py fetch    # 拉取所有示例
  python3 collect_examples.py stats    # 统计
"""
import json
import os
import subprocess
from pathlib import Path

BASE = Path(__file__).parent
EXAMPLES_DIR = BASE / "examples"
EXAMPLES_DIR.mkdir(exist_ok=True)

# 优质代码来源
SOURCES = {
    # === Python 安全工具（学写扫描器） ===
    "slither-detectors": {
        "desc": "Slither 漏洞检测器 - 学习如何写检测规则",
        "files": [
            "https://raw.githubusercontent.com/crytic/slither/master/slither/detectors/reentrancy/reentrancy_eth.py",
            "https://raw.githubusercontent.com/crytic/slither/master/slither/detectors/attributes/incorrect_solc.py",
            "https://raw.githubusercontent.com/crytic/slither/master/slither/detectors/statements/tx_origin.py",
            "https://raw.githubusercontent.com/crytic/slither/master/slither/detectors/shadowing/state.py",
        ],
    },
    "mythril-modules": {
        "desc": "Mythril 安全分析模块 - 符号执行检测",
        "files": [
            "https://raw.githubusercontent.com/Consensys/mythril/develop/mythril/analysis/module/modules/ether_thief.py",
            "https://raw.githubusercontent.com/Consensys/mythril/develop/mythril/analysis/module/modules/suicide.py",
            "https://raw.githubusercontent.com/Consensys/mythril/develop/mythril/analysis/module/modules/unchecked_retval.py",
        ],
    },
    "web3py-patterns": {
        "desc": "Web3.py 最佳实践",
        "files": [
            "https://raw.githubusercontent.com/ethereum/web3.py/main/web3/middleware/signing.py",
            "https://raw.githubusercontent.com/ethereum/web3.py/main/web3/contract/contract.py",
        ],
    },

    # === Solidity 标准合约（学习审计目标） ===
    "openzeppelin": {
        "desc": "OpenZeppelin 标准合约 - 安全合约的标杆",
        "files": [
            "https://raw.githubusercontent.com/OpenZeppelin/openzeppelin-contracts/master/contracts/token/ERC20/ERC20.sol",
            "https://raw.githubusercontent.com/OpenZeppelin/openzeppelin-contracts/master/contracts/access/Ownable.sol",
            "https://raw.githubusercontent.com/OpenZeppelin/openzeppelin-contracts/master/contracts/proxy/transparent/TransparentUpgradeableProxy.sol",
            "https://raw.githubusercontent.com/OpenZeppelin/openzeppelin-contracts/master/contracts/utils/ReentrancyGuard.sol",
        ],
    },

    # === 漏洞示例（学习识别问题） ===
    "damn-vulnerable-defi": {
        "desc": "DeFi 漏洞练习 - 真实漏洞模式",
        "files": [
            "https://raw.githubusercontent.com/tinchoabbate/damn-vulnerable-defi/v4.0.0/src/unstoppable/UnstoppableVault.sol",
            "https://raw.githubusercontent.com/tinchoabbate/damn-vulnerable-defi/v4.0.0/src/naive-receiver/NaiveReceiverPool.sol",
            "https://raw.githubusercontent.com/tinchoabbate/damn-vulnerable-defi/v4.0.0/src/side-entrance/SideEntranceLenderPool.sol",
        ],
    },
    "not-so-smart-contracts": {
        "desc": "Trail of Bits 漏洞模式集",
        "files": [
            "https://raw.githubusercontent.com/crytic/not-so-smart-contracts/master/reentrancy/Reentrancy.sol",
            "https://raw.githubusercontent.com/crytic/not-so-smart-contracts/master/integer_overflow/integer_overflow_1.sol",
            "https://raw.githubusercontent.com/crytic/not-so-smart-contracts/master/denial_of_service/auction.sol",
        ],
    },

    # === Python 工程最佳实践 ===
    "httpx-patterns": {
        "desc": "httpx 异步 HTTP - 优雅的 Python 网络代码",
        "files": [
            "https://raw.githubusercontent.com/encode/httpx/master/httpx/_client.py",
        ],
    },
}


def fetch_file(url: str, dest: Path) -> bool:
    try:
        result = subprocess.run(
            ["curl", "-sL", "--max-time", "10", url],
            capture_output=True, text=True, timeout=15
        )
        if result.returncode == 0 and len(result.stdout) > 100:
            dest.write_text(result.stdout, encoding="utf-8")
            return True
    except Exception as e:
        print(f"  ❌ {url}: {e}")
    return False


def cmd_fetch():
    total, ok = 0, 0
    for category, info in SOURCES.items():
        cat_dir = EXAMPLES_DIR / category
        cat_dir.mkdir(exist_ok=True)
        print(f"\n📦 {category}: {info['desc']}")
        for url in info["files"]:
            filename = url.split("/")[-1]
            dest = cat_dir / filename
            total += 1
            if dest.exists():
                print(f"  ⏭️  {filename} (已存在)")
                ok += 1
                continue
            if fetch_file(url, dest):
                size = dest.stat().st_size
                print(f"  ✅ {filename} ({size:,} bytes)")
                ok += 1
            else:
                print(f"  ❌ {filename}")
    print(f"\n📊 完成: {ok}/{total} 文件")


def cmd_stats():
    total_files, total_bytes = 0, 0
    for cat_dir in sorted(EXAMPLES_DIR.iterdir()):
        if not cat_dir.is_dir():
            continue
        files = list(cat_dir.glob("*"))
        size = sum(f.stat().st_size for f in files)
        total_files += len(files)
        total_bytes += size
        print(f"  {cat_dir.name}: {len(files)} 文件, {size:,} bytes")
    print(f"\n总计: {total_files} 文件, {total_bytes:,} bytes ({total_bytes/1024:.0f} KB)")


if __name__ == "__main__":
    import sys
    cmd = sys.argv[1] if len(sys.argv) > 1 else "fetch"
    if cmd == "fetch":
        cmd_fetch()
    elif cmd == "stats":
        cmd_stats()
    else:
        print(f"用法: {sys.argv[0]} fetch|stats")
