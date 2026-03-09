# Task-004 / qianduan 开工说明

## 任务目标
实现 **现代化轻量前端控制台**，直接围绕 5 个核心痛点完成页面与交互落地：
1. 收口分散命令行检查
2. 替代手工执行检查命令
3. 建立统一健康总览
4. 补齐低门槛可视操作
5. 升级为真正的运维控制台体验

## 技术口径
- 页面形态：单文件 HTML
- 前端框架：Vue 3（CDN）
- 样式：Tailwind CSS（CDN）
- 图表：ECharts
- 原则：不引入繁重打包体系，优先保证开发速度、暗黑控制台质感与局部无感刷新

## 输入产物
- `00_xuqiu/colima-control-center-prd.md`
- `01_sheji/ui-wireframe.md`
- `01_sheji/design-tokens.md`
- `02_houduan/status_schema.md`

## 期望输出
- `03_qianduan/index.html`
- `03_qianduan/components.md`
- `03_qianduan/task-004-report.md`

## 必做页面
### 1. Dashboard
目标：一眼看清系统是否健康
包含：
- Colima 状态卡
- Docker context 卡
- omxl 健康卡
- Worker 总览卡
- Acceptance 结果卡
- Alerts 摘要卡
- CPU / Memory / Disk 趋势或摘要区
- 快捷操作区

### 2. Containers
目标：减少回终端处理容器问题
包含：
- 搜索 / 筛选
- 容器卡片或表格切换
- 状态徽章
- 资源占用
- Start / Stop / Restart / Logs 按钮

### 3. Storage / Network / Health
目标：让磁盘、端口、服务健康状态不再分散
要求：
- 每页都要直接对应至少 1 个核心痛点
- 信息层级清晰，异常高亮

## 交互要求
- 支持手动刷新
- 支持自动轮询
- 操作按钮带 loading / success / error 反馈
- 危险动作不在 V1 默认暴露
- 所有状态变化尽量局部刷新，避免整页闪烁

## 视觉要求
- 暗黑模式
- 卡片化布局
- 高对比状态色
- 运维控制台气质
- 首屏优先展示“健康、异常、动作”三类信息

## 依赖接口
- `GET /api/status/overview`
- `GET /api/status/containers`
- `GET /api/status/storage`
- `GET /api/status/network`
- `GET /api/status/health`
- `POST /api/control/container/start`
- `POST /api/control/container/stop`
- `POST /api/control/container/restart`
- `POST /api/control/acceptance/run`

## 验收要点
- 首页能在 3 秒内完成首屏状态呈现
- 异常容器可视化明显
- 低风险控制动作可触发并反馈结果
- 自动刷新可用且不会造成界面混乱
- 页面结构与交互能逐项映射 5 个核心痛点

## 回滚说明
- 删除本任务新增前端文件
- 恢复 task-004 前的目录状态
