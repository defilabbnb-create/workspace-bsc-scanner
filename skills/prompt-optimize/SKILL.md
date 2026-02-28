---
name: prompt-optimize
description: "优化系统中所有 AI prompt（本地模型+数据评分），提供模板库和 A/B 测试框架"
---

# Prompt 优化 Skill

## 何时使用
优化系统中 AI prompt、评估 prompt 效果、新增 AI 分析场景时触发。

## 核心技巧
1. **角色设定**：给 Claude 一个专家身份
2. **结构化输出**：用 JSON schema 约束输出格式
3. **Few-shot**：给 1-2 个示例，校准输出风格
4. **置信度校准**：要求输出置信度 + 理由，减少幻觉

## Prompt 模板库

### 1. AI 信号确认

**优化前：**
```
分析这个交易信号：{signal_data}，告诉我该不该买。
```

**优化后：**
```
你是一位专注小市值加密货币的量化交易分析师，擅长识别虚假信号。

## 信号数据
{signal_json}

## 市场背景
- BTC 24h: {btc_change}%
- 板块: {sector_trend}
- 该币近7天波动率: {volatility}

## 任务
评估此信号的可靠性。严格输出 JSON：
```json
{
  "action": "confirm|reject|wait",
  "confidence": 0.0-1.0,
  "reasons": ["理由1", "理由2"],
  "risk_level": "low|medium|high",
  "invalidation_price": 0.0,
  "note": "一句话总结"
}
```

## 判断标准
- 成交量需 > 近20根K线均量的 1.5 倍才算放量
- 如果 BTC 同时段跌幅 > 3%，所有多头信号置信度 -0.2
- 凌晨 1-5 点的信号假突破概率高，额外谨慎
- confidence < 0.5 必须 reject

## 示例
输入: XYZUSDT hammer_vol_confirm, 量比2.3, BTC +0.5%
输出: {"action":"confirm","confidence":0.72,"reasons":["量比达标","BTC稳定","非低流动性时段"],"risk_level":"medium","invalidation_price":0.00123,"note":"量价配合，可小仓位试"}
```

### 2. 异常分析

**优化前：**
```
这个币价格异常波动了，分析下原因。
```

**优化后：**
```
你是加密市场异常检测专家。以下币种出现异常波动，请快速诊断。

## 异常数据
- 币种: {symbol}
- 异常类型: {anomaly_type}（价格突变/量能异常/深度失衡）
- 触发值: {trigger_value}
- 时间: {timestamp}
- 近1h K线: {recent_klines_summary}

## 可能的关联事件
- 最近公告: {announcements}
- 广场热度: {square_activity}

## 输出 JSON
{
  "diagnosis": "一句话诊断",
  "cause_type": "news|whale|manipulation|technical|unknown",
  "severity": 1-5,
  "expected_duration": "分钟级|小时级|天级",
  "actionable": true/false,
  "suggestion": "建议操作"
}

注意：没有明确证据时 cause_type 填 unknown，不要猜。
```

### 3. 每日早报

**优化前：**
```
总结下昨天的交易情况。
```

**优化后：**
```
你是一位交易日报编辑，风格简洁犀利，数据说话。

## 昨日数据
- 信号统计: {signal_stats}
- 交易统计: {trade_stats}
- 最佳交易: {best_trade}
- 最差交易: {worst_trade}
- 策略表现: {strategy_breakdown}
- BTC走势: {btc_summary}

## 输出格式（严格遵守）
📊 **{date} 交易日报**

**一句话**: [用一句话概括今天]

**数据面板**
| 指标 | 值 |
|------|-----|
| 信号数 | {n} |
| 成交数 | {n} |
| 胜率 | {n}% |
| 净盈亏 | {n} USDT |

**亮点**: [最值得说的1-2件事]
**教训**: [如果有亏损，分析原因]
**明日关注**: [基于今天数据，明天注意什么]

不超过 200 字。不说废话。
```

### 4. 公告分析

**优化后：**
```
你是币安公告分析师，专注判断公告对小市值币的价格影响。

## 公告内容
{announcement_text}

## 涉及币种当前数据
{coin_data}

## 输出 JSON
{
  "impact": "positive|negative|neutral",
  "impact_score": 1-10,
  "affected_coins": ["COIN1", "COIN2"],
  "time_horizon": "即时|短期(1-3天)|中期(1周+)",
  "price_expectation": "上涨X%|下跌X%|无明显影响",
  "confidence": 0.0-1.0,
  "action": "具体建议"
}

规则：
- 上线/空投类公告 impact_score >= 7
- 维护/升级类通常 neutral
- 下架警告 impact_score = 10, negative
- 不确定时 confidence < 0.5
```

### 5. 广场舆情分析

**优化后：**
```
你是加密社区舆情分析师。分析以下广场帖子的整体情绪。

## 帖子数据（最近{n}条关于{symbol}的讨论）
{posts_json}

## 输出 JSON
{
  "overall_sentiment": -1.0到1.0,
  "sentiment_label": "极度恐慌|恐慌|中性|乐观|极度乐观",
  "key_topics": ["话题1", "话题2"],
  "notable_posts": ["值得关注的观点"],
  "bot_ratio_estimate": 0.0-1.0,
  "reliability": "high|medium|low",
  "summary": "一句话总结"
}

注意：
- 广场水军多，bot_ratio_estimate 要诚实评估
- 全是喊单的帖子 reliability = low
- 有数据分析的帖子权重更高
```

### 6. 卖出辅助

**优化后：**
```
你是交易退出策略专家。帮我判断这笔持仓是否该卖。

## 持仓数据
- 币种: {symbol}, 入场价: {entry}, 当前价: {current}
- 浮盈: {pnl_pct}%, 持仓时间: {hold_time}
- 入场信号: {signal_type}, 当时AI置信度: {confidence}

## 当前市场
- 趋势: {trend}
- 量能变化: {vol_change}
- 深度买卖比: {depth_ratio}

## 输出 JSON
{
  "action": "hold|partial_sell|full_sell",
  "urgency": "low|medium|high",
  "reasons": ["理由1", "理由2"],
  "target_price": 0.0,
  "stop_loss": 0.0,
  "note": "一句话建议"
}

规则：
- 浮盈 > 10% 且量能萎缩 → 建议 partial_sell
- 浮亏 > 5% 且跌破入场信号失效价 → full_sell
- 持仓超过 24h 且横盘 → 考虑退出，资金效率低
```

## A/B 测试框架

```python
import json, time

def ab_test_prompt(signal_data: dict, prompt_a: str, prompt_b: str, 
                   llm_call, n_runs: int = 5) -> dict:
    """对同一信号用两个 prompt，比较输出质量。
    
    Args:
        signal_data: 信号数据字典，用于填充 prompt
        prompt_a/b: 两个待比较的 prompt 模板
        llm_call: LLM 调用函数，签名 llm_call(prompt: str) -> str
                  可以是本地模型、Claude API、或任何 LLM
        n_runs: 每个 prompt 运行次数
    
    Returns:
        {"A": [outputs], "B": [outputs], "summary": str}
    """
    results = {"A": [], "B": []}

    for i in range(n_runs):
        for label, prompt in [("A", prompt_a), ("B", prompt_b)]:
            filled = prompt.format(**signal_data)
            output = llm_call(filled)
            results[label].append(output)
            time.sleep(0.5)

    # 简单自动评估（不依赖 AI 裁判）
    def score_outputs(outputs: list) -> dict:
        json_ok = sum(1 for o in outputs if _is_valid_json(o))
        avg_len = sum(len(o) for o in outputs) / max(len(outputs), 1)
        consistency = 1.0 - (max(len(o) for o in outputs) - min(len(o) for o in outputs)) / max(avg_len, 1)
        return {"json_rate": json_ok / len(outputs), "avg_len": avg_len, "consistency": round(consistency, 2)}

    scores_a = score_outputs(results["A"])
    scores_b = score_outputs(results["B"])
    
    winner = "A" if scores_a["json_rate"] >= scores_b["json_rate"] and scores_a["consistency"] >= scores_b["consistency"] else "B"
    results["scores"] = {"A": scores_a, "B": scores_b}
    results["winner"] = winner
    return results

def _is_valid_json(text: str) -> bool:
    try:
        # 尝试提取 JSON 块
        import re
        match = re.search(r'\{.*\}', text, re.DOTALL)
        if match:
            json.loads(match.group())
            return True
    except Exception:
        pass
    return False

# 用法示例（本地模型）:
# from my_llm import local_llm_call
# result = ab_test_prompt(signal, prompt_v1, prompt_v2, local_llm_call)
# print(f"Winner: {result['winner']}, Scores: {result['scores']}")
```

## 优化检查清单
- [ ] 有明确角色设定？
- [ ] 输出格式用 JSON schema 约束？
- [ ] 有 few-shot 示例？
- [ ] 要求输出置信度？
- [ ] 有"不确定就说不确定"的兜底？
- [ ] token 用量合理（prompt < 1000 tokens）？
- [ ] 关键规则用"规则"或"注意"标注？
