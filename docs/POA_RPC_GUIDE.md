# PoA RPC 指南

## 当前结论
PoA / Anvil fork 的 RPC 选择不能只看单次最低延迟，必须优先看并发稳定性、限流表现、P95 延迟。

## 当前优先级（按当前机器实测）
1. `https://bsc-dataseed2.binance.org/`
2. `https://bsc.publicnode.com`
3. `https://bsc-dataseed4.binance.org/`
4. `https://bnb.rpc.subquery.network/public`
5. `https://bsc-dataseed.binance.org/`
6. `https://bsc-dataseed3.binance.org/`
7. `https://bsc-dataseed1.binance.org/`

## 不推荐作为高并发主入口
- `https://bnb.api.onfinality.io/public`
  - 单次请求很快
  - 但在并发测试中出现明显 `429 Too Many Requests`
  - 更适合作为低频备用，不适合作为高并发主 RPC

## 并发测试摘要
测试方法：`eth_blockNumber`

- `bsc-dataseed2`
  - c=12, n=48 → 成功率 100%
  - c=24, n=96 → 成功率 99%
- `bsc.publicnode.com`
  - c=24, n=96 → 成功率 100%
- `bsc-dataseed4`
  - c=24, n=96 → 成功率 100%
- `subquery`
  - 中低并发表现稳定
  - 更高并发下尾延迟上升明显
- `onfinality`
  - 高并发下大量 429

## 生产建议
- 主 RPC：`bsc-dataseed2`
- 第一备份：`bsc.publicnode.com`
- 第二备份：`bsc-dataseed4`
- 低频备用：`subquery`
- 限流敏感备用：`onfinality`
