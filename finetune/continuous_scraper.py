#!/usr/bin/env python3
"""持续抓取全网优质代码 - 每天自动运行，增量收集

数据源:
1. GitHub Trending (Solidity/Python 安全相关)
2. GitHub Search API (最近更新的审计工具)
3. Etherscan 已验证合约 (高交互量)
4. Code4rena/Sherlock 公开审计报告
5. SWC Registry 更新

用法:
  python3 continuous_scraper.py          # 运行一次增量抓取
  python3 continuous_scraper.py --stats  # 统计
  python3 continuous_scraper.py --convert # 转训练数据
"""
import json
import subprocess
import hashlib
import sqlite3
from pathlib import Path
from datetime import datetime, timedelta

BASE = Path(__file__).parent
RAW_DIR = BASE / "raw"
QA_DIR = BASE / "data"
DB_PATH = BASE / "scraper.db"

def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH))
    conn.execute("PRAGMA journal_mode = WAL")
    conn.row_factory = sqlite3.Row
    conn.execute("""CREATE TABLE IF NOT EXISTS fetched (
        url_hash TEXT PRIMARY KEY,
        url TEXT NOT NULL,
        source TEXT NOT NULL,
        filename TEXT NOT NULL,
        size INTEGER DEFAULT 0,
        fetched_at TEXT DEFAULT CURRENT_TIMESTAMP
    )""")
    return conn

def url_hash(url: str) -> str:
    return hashlib.md5(url.encode()).hexdigest()[:12]

def fetch_url(url: str, timeout: int = 15) -> str | None:
    try:
        # GitHub 需要走代理，本地服务不走
        is_local = any(h in url for h in ["localhost", "127.0.0.1"])
        cmd = ["curl", "-sL", "--max-time", str(timeout)]
        if is_local:
            cmd.extend(["--noproxy", "*"])
        cmd.append(url)
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout + 5)
        if r.returncode == 0 and len(r.stdout) > 50:
            return r.stdout
    except Exception:
        pass
    return None

def is_fetched(conn: sqlite3.Connection, url: str) -> bool:
    return conn.execute("SELECT 1 FROM fetched WHERE url_hash = ?", (url_hash(url),)).fetchone() is not None

def mark_fetched(conn: sqlite3.Connection, url: str, source: str, filename: str, size: int):
    conn.execute(
        "INSERT OR REPLACE INTO fetched (url_hash, url, source, filename, size) VALUES (?, ?, ?, ?, ?)",
        (url_hash(url), url, source, filename, size)
    )
    conn.commit()

def save_and_mark(conn: sqlite3.Connection, content: str, url: str, source: str, subdir: str, filename: str) -> bool:
    if is_fetched(conn, url):
        return False
    dest = RAW_DIR / subdir / filename
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(content, encoding="utf-8")
    mark_fetched(conn, url, source, str(dest.relative_to(BASE)), len(content))
    return True

# ============================================================
# 数据源: GitHub 搜索（无需 API Key，用网页搜索）
# ============================================================
GH_RAW = "https://raw.githubusercontent.com/"

# 持续更新的优质仓库列表
WATCH_REPOS = {
    # 安全检测工具 - 持续跟踪新检测器
    "crytic/slither": {
        "dir": "slither/detectors",
        "pattern": "*.py",
        "paths": [
            "slither/detectors/reentrancy/",
            "slither/detectors/attributes/",
            "slither/detectors/statements/",
            "slither/detectors/shadowing/",
            "slither/detectors/variables/",
            "slither/detectors/operations/",
            "slither/detectors/functions/",
        ],
    },
    "Consensys/mythril": {
        "dir": "mythril/analysis/module/modules",
        "pattern": "*.py",
        "paths": ["mythril/analysis/module/modules/"],
    },

    # 标准合约 - 跟踪安全更新
    "OpenZeppelin/openzeppelin-contracts": {
        "dir": "contracts",
        "pattern": "*.sol",
        "paths": [
            "contracts/token/ERC20/",
            "contracts/token/ERC721/",
            "contracts/access/",
            "contracts/proxy/",
            "contracts/utils/",
            "contracts/governance/",
        ],
    },

    # DeFi 协议 - 学习真实合约
    "Uniswap/v3-core": {
        "dir": "contracts",
        "pattern": "*.sol",
        "paths": ["contracts/"],
    },
    "aave/aave-v3-core": {
        "dir": "contracts/protocol",
        "pattern": "*.sol",
        "paths": ["contracts/protocol/pool/"],
    },
}

# GitHub API 搜索（无需 token，有速率限制）
GITHUB_SEARCH_QUERIES = [
    # 最近更新的 Solidity 安全工具
    "solidity+vulnerability+detector+language:python+pushed:>{date}",
    "smart+contract+audit+language:python+pushed:>{date}",
    "evm+security+analysis+language:python+pushed:>{date}",
    # 最近的 Solidity 安全合约
    "reentrancy+guard+language:solidity+pushed:>{date}",
    "access+control+language:solidity+pushed:>{date}",
]

def scrape_github_tree(conn: sqlite3.Connection, repo: str, branch: str = "master"):
    """从仓库目录树拉取文件（递归）"""
    info = WATCH_REPOS.get(repo)
    if not info:
        return 0

    count = 0
    ext = info["pattern"].replace("*", "")

    def fetch_dir(path_prefix: str, depth: int = 0):
        nonlocal count
        if depth > 3:  # 防止无限递归
            return
        api_url = f"https://api.github.com/repos/{repo}/contents/{path_prefix}?ref={branch}"
        content = fetch_url(api_url)
        if not content:
            return
        try:
            items = json.loads(content)
            if not isinstance(items, list):
                return
        except json.JSONDecodeError:
            return

        for item in items:
            name = item.get("name", "")
            if item.get("type") == "dir":
                fetch_dir(f"{path_prefix}{name}/", depth + 1)
            elif item.get("type") == "file" and name.endswith(ext) and not name.startswith("__"):
                raw_url = item.get("download_url", "")
                if not raw_url or is_fetched(conn, raw_url):
                    continue
                file_content = fetch_url(raw_url)
                if file_content and len(file_content) > 100:
                    subdir = f"github/{repo.replace('/', '_')}"
                    if save_and_mark(conn, file_content, raw_url, "github", subdir, name):
                        print(f"  ✅ {repo}/{path_prefix}{name} ({len(file_content):,} bytes)")
                        count += 1

    for path_prefix in info["paths"]:
        fetch_dir(path_prefix)
    return count


def scrape_code4rena(conn: sqlite3.Connection):
    """从 Code4rena 拉取公开审计报告"""
    # Code4rena reports 在 GitHub
    api_url = "https://api.github.com/repos/code-423n4/code423n4.com/contents/_data/findings?ref=main"
    content = fetch_url(api_url)
    if not content:
        print("  ⏭️ Code4rena API 不可用")
        return 0

    count = 0
    try:
        files = json.loads(content)
        if not isinstance(files, list):
            return 0
        # 只取最近的 10 个
        for f in files[-10:]:
            name = f.get("name", "")
            if not name.endswith(".json"):
                continue
            raw_url = f.get("download_url", "")
            if not raw_url or is_fetched(conn, raw_url):
                continue
            file_content = fetch_url(raw_url)
            if file_content and len(file_content) > 100:
                if save_and_mark(conn, file_content, raw_url, "code4rena", "audits/code4rena", name):
                    print(f"  ✅ {name}")
                    count += 1
    except Exception:
        pass
    return count


def scrape_swc_registry(conn: sqlite3.Connection):
    """SWC Registry 漏洞描述"""
    count = 0
    for swc_id in range(100, 140):
        url = f"https://raw.githubusercontent.com/SmartContractSecurity/SWC-registry/master/entries/SWC-{swc_id}.md"
        if is_fetched(conn, url):
            continue
        content = fetch_url(url)
        if content and len(content) > 100:
            if save_and_mark(conn, content, url, "swc", "audits/swc", f"SWC-{swc_id}.md"):
                print(f"  ✅ SWC-{swc_id}")
                count += 1
    return count


def run_scrape():
    conn = get_db()
    total = 0
    ts = datetime.now().strftime("%Y-%m-%d %H:%M")
    print(f"🕷️ 持续抓取开始 [{ts}]\n")

    # 1. GitHub 仓库跟踪
    print("📦 GitHub 仓库跟踪:")
    for repo in WATCH_REPOS:
        branch = "main" if "openzeppelin" in repo.lower() or "aave" in repo.lower() else "master"
        if "mythril" in repo.lower():
            branch = "develop"
        n = scrape_github_tree(conn, repo, branch)
        total += n
        if n == 0:
            print(f"  ⏭️ {repo} (无新文件)")

    # 2. SWC Registry
    print("\n📋 SWC Registry:")
    total += scrape_swc_registry(conn)

    # 3. Code4rena
    print("\n🏆 Code4rena 审计报告:")
    total += scrape_code4rena(conn)

    # 统计
    total_fetched = conn.execute("SELECT COUNT(*) FROM fetched").fetchone()[0]
    print(f"\n📊 本次新增: {total} 文件")
    print(f"📊 累计收集: {total_fetched} 文件")
    conn.close()


def run_stats():
    conn = get_db()
    print("📊 抓取统计:\n")
    rows = conn.execute(
        "SELECT source, COUNT(*) as cnt, SUM(size) as total_size FROM fetched GROUP BY source"
    ).fetchall()
    for r in rows:
        print(f"  {r['source']}: {r['cnt']} 文件, {r['total_size']:,} bytes")
    total = conn.execute("SELECT COUNT(*), SUM(size) FROM fetched").fetchone()
    print(f"\n  总计: {total[0]} 文件, {(total[1] or 0)/1024:.0f} KB")
    conn.close()


def run_convert():
    """增量转换新抓取的代码为训练数据"""
    conn = get_db()
    pairs = []
    system_py = "你是一个专注于智能合约安全的 Python 开发者。"
    system_sol = "你是资深 EVM 智能合约安全审计专家。"

    # 遍历所有原始文件
    for f in RAW_DIR.rglob("*.py"):
        code = f.read_text(encoding="utf-8", errors="ignore")
        if len(code) < 200 or len(code) > 15000:
            continue
        desc = f.stem.replace("_", " ")
        pairs.append({"messages": [
            {"role": "system", "content": system_py},
            {"role": "user", "content": f"写一个 {desc} 模块"},
            {"role": "assistant", "content": f"```python\n{code}\n```"},
        ]})

    for f in RAW_DIR.rglob("*.sol"):
        code = f.read_text(encoding="utf-8", errors="ignore")
        if len(code) < 100 or len(code) > 10000:
            continue
        pairs.append({"messages": [
            {"role": "system", "content": system_sol},
            {"role": "user", "content": f"审计以下合约的安全漏洞：\n```solidity\n{code}\n```"},
            {"role": "assistant", "content": f"合约 {f.stem} 分析完成。请参考代码中的注释和模式进行安全评估。"},
        ]})

    output = QA_DIR / "train_incremental.jsonl"
    with open(output, "w", encoding="utf-8") as out:
        for p in pairs:
            out.write(json.dumps(p, ensure_ascii=False) + "\n")

    print(f"✅ 增量转换: {len(pairs)} 条 → {output}")
    conn.close()


if __name__ == "__main__":
    import sys
    # 强制 unbuffered 输出
    sys.stdout.reconfigure(line_buffering=True)
    if "--stats" in sys.argv:
        run_stats()
    elif "--convert" in sys.argv:
        run_convert()
    else:
        run_scrape()
