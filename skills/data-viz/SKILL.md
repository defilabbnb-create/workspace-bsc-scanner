---
name: data-viz
description: "用 Plotly 为交易数据生成交互式可视化图表"
---

# 数据可视化 Skill

## 何时使用
用户要求画图、看趋势、对比策略、查看收益曲线时触发。

## 配色规范
```python
COLORS = {
    "profit": "#2e7d32",   # 盈利绿
    "loss": "#c62828",     # 亏损红
    "neutral": "#9e9e9e",  # 中性灰
    "signal": "#ff9800",   # 信号橙
    "bg": "#1a1a2e",       # 深色背景
    "grid": "#2a2a3e",     # 网格线
}
```

## 数据源
- SQLite: `data/lowcap.db`（通过 `src/store/db.get_conn()` 或相对路径）
- 表: `klines`, `signal_journal`, `sim_trades`, `tickers`

## 输出方式
- Streamlit: `st.plotly_chart(fig, use_container_width=True)`
- 保存: `fig.write_html("output.html")` 或 `fig.write_image("output.png")`

## 通用初始化代码
```python
import sqlite3, os
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(BASE, "data", "lowcap.db")
COLORS = {"profit":"#2e7d32","loss":"#c62828","neutral":"#9e9e9e","signal":"#ff9800","bg":"#1a1a2e","grid":"#2a2a3e"}

def get_conn():
    conn = sqlite3.connect(DB, timeout=10)
    conn.execute("PRAGMA busy_timeout = 5000")
    return conn

def apply_theme(fig):
    fig.update_layout(
        template="plotly_dark", paper_bgcolor=COLORS["bg"], plot_bgcolor=COLORS["bg"],
        font=dict(color="#e0e0e0"), xaxis=dict(gridcolor=COLORS["grid"]),
        yaxis=dict(gridcolor=COLORS["grid"]), margin=dict(l=40,r=20,t=40,b=30)
    )
    return fig
```

## 图表模板

### 1. K线图 + 成交量 + 信号标注
```python
def plot_kline_with_signals(symbol, days=30):
    conn = get_conn()
    kdf = pd.read_sql(f"""
        SELECT open_time, open, high, low, close, volume FROM klines
        WHERE symbol='{symbol}' ORDER BY open_time DESC LIMIT {days*24}
    """, conn)
    kdf["open_time"] = pd.to_datetime(kdf["open_time"], unit="ms")
    sdf = pd.read_sql("SELECT strategy, ts FROM signal_journal WHERE symbol = ? ORDER BY ts DESC LIMIT 50", conn, params=(symbol,))
    conn.close()

    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.7, 0.3], vertical_spacing=0.02)
    fig.add_trace(go.Candlestick(x=kdf["open_time"], open=kdf["open"], high=kdf["high"],
        low=kdf["low"], close=kdf["close"], increasing_line_color=COLORS["profit"],
        decreasing_line_color=COLORS["loss"], name="K线"), row=1, col=1)
    fig.add_trace(go.Bar(x=kdf["open_time"], y=kdf["volume"], marker_color=COLORS["neutral"],
        opacity=0.5, name="成交量"), row=2, col=1)
    if not sdf.empty:
        sdf["time"] = pd.to_datetime(sdf["ts"], unit="ms")
        for _, s in sdf.iterrows():
            fig.add_vline(x=s["time"], line_dash="dot", line_color=COLORS["signal"],
                annotation_text=s["strategy"], row=1, col=1)
    return apply_theme(fig)
```

### 2. 资金曲线（Equity Curve）
```python
def plot_equity_curve():
    conn = get_conn()
    df = pd.read_sql("""
        SELECT symbol, strategy, pnl_pct, exit_ts, exit_reason,
               pnl_pct / 100.0 * 1000 AS pnl_usdt
        FROM sim_trades WHERE status = 'closed' AND exit_ts IS NOT NULL
        ORDER BY exit_ts
    """, conn)
    conn.close()
    # ⚠️ pnl_pct 已是百分比(5.2=5.2%), pnl_usdt 按1000U本金估算
    df["exit_time"] = pd.to_datetime(df["exit_ts"], unit="ms")
    df["cum_pnl"] = df["pnl_usdt"].cumsum()
    df["drawdown"] = df["cum_pnl"] - df["cum_pnl"].cummax()

    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.7, 0.3], vertical_spacing=0.02)
    fig.add_trace(go.Scatter(x=df["exit_time"], y=df["cum_pnl"], fill="tozeroy",
        line=dict(color=COLORS["profit"]), name="累计收益"), row=1, col=1)
    fig.add_trace(go.Scatter(x=df["exit_time"], y=df["drawdown"], fill="tozeroy",
        line=dict(color=COLORS["loss"]), name="回撤"), row=2, col=1)
    return apply_theme(fig)
```

### 3. 策略对比柱状图
```python
def plot_strategy_comparison():
    conn = get_conn()
    df = pd.read_sql("""
        SELECT strategy, pnl_pct FROM sim_trades WHERE status = 'closed'
    """, conn)
    conn.close()
    # ⚠️ pnl_pct 已是百分比
    df["pnl_usdt"] = df["pnl_pct"] / 100.0 * 1000
    stats = df.groupby("strategy").agg(
        total_pnl=("pnl_usdt", "sum"), win_rate=("pnl_pct", lambda x: (x>0).mean()),
        trades=("pnl_pct", "count")
    ).reset_index()
    colors = [COLORS["profit"] if v > 0 else COLORS["loss"] for v in stats["total_pnl"]]

    fig = make_subplots(rows=1, cols=2, subplot_titles=["总收益 (USDT)", "胜率"])
    fig.add_trace(go.Bar(x=stats["strategy"], y=stats["total_pnl"], marker_color=colors,
        text=stats["trades"].apply(lambda x: f"{x}笔"), name="收益"), row=1, col=1)
    fig.add_trace(go.Bar(x=stats["strategy"], y=stats["win_rate"]*100,
        marker_color=COLORS["signal"], name="胜率%"), row=1, col=2)
    return apply_theme(fig)
```

### 4. 信号分布散点图（收益 vs 评分）
```python
def plot_signal_scatter():
    conn = get_conn()
    df = pd.read_sql("""
        SELECT sj.symbol, sj.strategy, sj.ai_score, st.pnl_pct
        FROM signal_journal sj
        JOIN sim_trades st ON sj.symbol = st.symbol AND sj.strategy = st.strategy
            AND abs(sj.ts - st.ts) < 60000
        WHERE st.status = 'closed'
    """, conn)
    conn.close()
    # ⚠️ pnl_pct 已是百分比
    df["pnl_usdt"] = df["pnl_pct"] / 100.0 * 1000
    colors = [COLORS["profit"] if v > 0 else COLORS["loss"] for v in df["pnl_pct"]]

    fig = go.Figure(go.Scatter(x=df["ai_score"], y=df["pnl_pct"], mode="markers",
        marker=dict(color=colors, size=8, opacity=0.7),
        text=df.apply(lambda r: f"{r['symbol']} {r['strategy']}", axis=1), hoverinfo="text+x+y"))
    fig.update_layout(xaxis_title="数据评分", yaxis_title="收益 (%)", title="信号收益 vs 评分")
    return apply_theme(fig)
```

### 5. 胜率热力图（策略 × 时段）
```python
def plot_winrate_heatmap():
    conn = get_conn()
    df = pd.read_sql("""
        SELECT strategy, ts, pnl_pct FROM sim_trades WHERE status = 'closed'
    """, conn)
    conn.close()
    df["hour"] = pd.to_datetime(df["ts"], unit="ms").dt.hour
    df["win"] = (df["pnl_pct"] > 0).astype(int)
    pivot = df.pivot_table(values="win", index="strategy", columns="hour", aggfunc="mean").fillna(0)

    fig = go.Figure(go.Heatmap(z=pivot.values, x=[f"{h}:00" for h in pivot.columns],
        y=pivot.index, colorscale=[[0, COLORS["loss"]], [0.5, COLORS["neutral"]], [1, COLORS["profit"]]],
        text=((pivot.values*100).round(1)).astype(str), texttemplate="%{text}%"))
    fig.update_layout(title="胜率热力图（策略 × 小时）", xaxis_title="小时", yaxis_title="策略")
    return apply_theme(fig)
```

## 使用提示
- 用户说"画个图"→ 先问清楚要看什么数据
- 默认用深色主题，适合长时间盯盘
- 大数据量时用 `df.tail(1000)` 限制点数，避免卡顿
- 保存 HTML 比 PNG 更好，支持交互缩放
