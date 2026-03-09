# Task-004 报告 - 前端

## 页面变更
- 新增 `03_qianduan/index.html`
- 使用 **Vue 3（CDN）+ Tailwind CSS（CDN）+ ECharts** 实现单文件控制台骨架
- 已覆盖 Dashboard / Containers / Health feedback 三级核心视图

## 交互变化
- 支持 `Refresh All`
- 支持 `Run Acceptance`
- 支持容器 `Start / Stop / Restart`
- 支持自动轮询开关
- 支持 action feedback 区显示接口返回结果

## 依赖接口
- `GET /api/status/overview`
- `GET /api/status/containers`
- `POST /api/control/container/start`
- `POST /api/control/container/stop`
- `POST /api/control/container/restart`
- `POST /api/control/acceptance/run`

## 验收方法
1. 启动 FastAPI 服务
2. 打开 `03_qianduan/index.html`
3. 验证首屏状态卡是否加载
4. 验证容器列表是否展示
5. 点击控制按钮，确认页面收到结构化反馈
