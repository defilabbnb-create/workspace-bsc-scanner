# SearXNG 实际接入说明 - Colima Control Center

## 目标
将 SearXNG 作为 Colima Control Center 多角色协作的统一外网 research layer 接入，用于增强最佳实践搜索、协议设计搜索、实现参考搜索与测试模板搜索。

## 推荐部署方式
### 方案 A：本机 Docker 部署
适合：
- 快速本地可用
- 低门槛验证
- 先跑通再细化

示例：
```bash
docker run -d \
  --name searxng \
  -p 18080:8080 \
  -v $PWD/searxng:/etc/searxng \
  searxng/searxng
```

启动后访问：
- `http://127.0.0.1:18080`

### 方案 B：反代到内网固定域名
适合：
- 多设备复用
- OpenClaw 浏览器侧直接访问
- 后续接团队统一入口

建议：
- Nginx / Caddy 反代
- 内网固定域名如 `http://searxng.local`

## OpenClaw 集成建议
### 最小可用集成
把 SearXNG 作为：
- 浏览器 research 入口
- `web_search` 不可用时的后备入口

### 推荐工作流
1. 先查本地文档 / 本地状态
2. 本地不足时，再用 SearXNG 做外网补充
3. 把结论沉淀回：
   - `dispatch_protocol.md`
   - `team_playbook.md`
   - `test-plan.md`
   - `defects.json`
   - 各角色 report

## 四角色固定搜索模版
### `chanpin`
```text
multi-agent orchestration watchdog retry dead letter queue release gate defect triage best practices
```

### `houduan`
```text
FastAPI control API error envelope retry degrade background task subprocess best practices
```

### `qianduan`
```text
operations dashboard alerts empty error loading drawer action feedback UX best practices
```

### `ceshi`
```text
test plan checklist defect triage release gate blocker severity template operations dashboard
```

## 搜索白名单来源
优先：
- 官方文档
- GitHub / issues / discussions
- RFC / 规范
- 高质量技术博客

低优先级：
- 内容农场
- 纯搬运站
- 无作者署名的聚合页

## 去噪规则
- 关键结论至少双来源验证
- 涉及架构设计必须回写本地文档
- 搜索结果不能直接覆盖本地事实
- 搜索结论必须结合项目约束：
  - FastAPI
  - 单文件 HTML
  - Vue 3 CDN
  - Tailwind CDN
  - ECharts
  - V1 只开放低风险动作

## 对当前项目的使用优先级
### 第一优先级
- dispatch / retry / watchdog / dead-letter
- release gate / failed_in_verification / ready_for_retest

### 第二优先级
- 控制台信息架构
- alerts / logs / action feedback

### 第三优先级
- 测试模板 / 缺陷模板 / blocker 分级

## 验收标准
SearXNG 接入完成后，至少满足：
- 浏览器可访问
- 四角色有固定搜索模版
- 搜索结果可沉淀回本地协议文档
- 不会替代本地事实源
