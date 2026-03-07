#!/usr/bin/env python3
"""mlx-lm 极致性能测试与监控"""
import requests
import time
import json
from datetime import datetime

BASE_URL = "http://localhost:1234"

def test_inference_speed():
    """测试推理速度"""
    print("="*80)
    print("🧪 测试 1: 推理速度")
    print("="*80)
    
    prompts = [
        "你好，请介绍一下你自己",
        "分析这个智能合约的安全性",
        "生成一个 Python 函数来计算斐波那契数列"
    ]
    
    results = []
    
    for i, prompt in enumerate(prompts, 1):
        print(f"\n测试 {i}/3: {prompt[:30]}...")
        
        start = time.time()
        response = requests.post(
            f"{BASE_URL}/v1/completions",
            json={
                "prompt": prompt,
                "max_tokens": 500,
                "temperature": 0.7
            },
            proxies={"http": None, "https": None}
        )
        elapsed = time.time() - start
        
        if response.status_code == 200:
            data = response.json()
            text = data["choices"][0]["text"]
            tokens = len(text.split())  # 粗略估计
            tok_per_sec = tokens / elapsed if elapsed > 0 else 0
            
            print(f"  ✅ 成功")
            print(f"  ⏱️  耗时: {elapsed:.2f}秒")
            print(f"  📊 生成: ~{tokens} tokens")
            print(f"  🚀 速度: ~{tok_per_sec:.1f} tok/s")
            print(f"  📝 内容: {text[:100]}...")
            
            results.append({
                "prompt": prompt,
                "elapsed": elapsed,
                "tokens": tokens,
                "tok_per_sec": tok_per_sec
            })
        else:
            print(f"  ❌ 失败: {response.status_code}")
    
    if results:
        avg_speed = sum(r["tok_per_sec"] for r in results) / len(results)
        avg_time = sum(r["elapsed"] for r in results) / len(results)
        print(f"\n📈 平均速度: {avg_speed:.1f} tok/s")
        print(f"⏱️  平均耗时: {avg_time:.2f}秒")
    
    return results

def test_long_context():
    """测试长上下文处理"""
    print("\n" + "="*80)
    print("🧪 测试 2: 长上下文处理")
    print("="*80)
    
    # 生成长文本
    long_text = "这是一个测试合约。" * 500  # ~1500 tokens
    prompt = f"分析以下合约:\n{long_text}\n\n请总结主要内容："
    
    print(f"输入长度: ~{len(long_text.split())} tokens")
    
    start = time.time()
    response = requests.post(
        f"{BASE_URL}/v1/completions",
        json={
            "prompt": prompt,
            "max_tokens": 200,
            "temperature": 0.7
        },
        proxies={"http": None, "https": None}
    )
    elapsed = time.time() - start
    
    if response.status_code == 200:
        print(f"✅ 长上下文处理成功")
        print(f"⏱️  耗时: {elapsed:.2f}秒")
        text = response.json()["choices"][0]["text"]
        print(f"📝 输出: {text[:200]}...")
    else:
        print(f"❌ 失败: {response.status_code}")

def test_concurrent_requests():
    """测试并发处理"""
    print("\n" + "="*80)
    print("🧪 测试 3: 并发处理能力")
    print("="*80)
    
    import concurrent.futures
    
    def single_request(i):
        start = time.time()
        response = requests.post(
            f"{BASE_URL}/v1/completions",
            json={
                "prompt": f"请生成第 {i} 个测试响应",
                "max_tokens": 100
            },
            proxies={"http": None, "https": None}
        )
        elapsed = time.time() - start
        return i, elapsed, response.status_code == 200
    
    num_requests = 4
    print(f"发送 {num_requests} 个并发请求...")
    
    start = time.time()
    with concurrent.futures.ThreadPoolExecutor(max_workers=num_requests) as executor:
        futures = [executor.submit(single_request, i) for i in range(1, num_requests+1)]
        results = [f.result() for f in concurrent.futures.as_completed(futures)]
    total_elapsed = time.time() - start
    
    success = sum(1 for _, _, ok in results if ok)
    print(f"\n✅ 成功: {success}/{num_requests}")
    print(f"⏱️  总耗时: {total_elapsed:.2f}秒")
    print(f"📊 平均每请求: {total_elapsed/num_requests:.2f}秒")
    
    for i, elapsed, ok in sorted(results):
        status = "✅" if ok else "❌"
        print(f"  {status} 请求 {i}: {elapsed:.2f}秒")

def test_structured_output():
    """测试结构化输出"""
    print("\n" + "="*80)
    print("🧪 测试 4: 结构化输出 (JSON)")
    print("="*80)
    
    prompt = """分析以下合约的风险。

请严格按照以下 JSON 格式输出，不要有任何额外文字：
{
  "risk_score": 0,
  "is_honeypot": false,
  "vulnerabilities": []
}

JSON 输出：
"""
    
    response = requests.post(
        f"{BASE_URL}/v1/completions",
        json={
            "prompt": prompt,
            "max_tokens": 300,
            "temperature": 0.3,
            "stop": ["\n\n"]
        },
        proxies={"http": None, "https": None}
    )
    
    if response.status_code == 200:
        text = response.json()["choices"][0]["text"]
        print(f"📝 原始输出:\n{text}")
        
        # 尝试解析 JSON
        import re
        json_match = re.search(r'\{.*\}', text, re.DOTALL)
        if json_match:
            try:
                parsed = json.loads(json_match.group(0))
                print(f"\n✅ JSON 解析成功:")
                print(json.dumps(parsed, indent=2, ensure_ascii=False))
            except:
                print(f"\n⚠️  JSON 解析失败")
        else:
            print(f"\n⚠️  未找到 JSON 格式")
    else:
        print(f"❌ 失败: {response.status_code}")

def monitor_performance():
    """性能监控"""
    print("\n" + "="*80)
    print("📊 性能监控")
    print("="*80)
    
    import subprocess
    
    # 查找进程
    result = subprocess.run(
        ["ps", "aux"],
        capture_output=True,
        text=True
    )
    
    for line in result.stdout.split('\n'):
        if 'mlx_lm.server' in line and '1234' in line:
            parts = line.split()
            cpu = parts[2]
            mem = parts[3]
            print(f"CPU: {cpu}%")
            print(f"内存: {mem}%")
            break
    
    # 内存使用
    result = subprocess.run(
        ["ps", "-p", "12252", "-o", "rss="],
        capture_output=True,
        text=True
    )
    if result.stdout.strip():
        mem_kb = int(result.stdout.strip())
        mem_gb = mem_kb / 1024 / 1024
        print(f"内存占用: {mem_gb:.2f} GB")

def main():
    print("\n" + "="*80)
    print("🚀 mlx-lm 极致性能测试")
    print("="*80)
    print(f"时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"服务: {BASE_URL}")
    print()
    
    # 运行所有测试
    test_inference_speed()
    test_long_context()
    test_concurrent_requests()
    test_structured_output()
    monitor_performance()
    
    print("\n" + "="*80)
    print("✅ 测试完成")
    print("="*80)

if __name__ == "__main__":
    main()
