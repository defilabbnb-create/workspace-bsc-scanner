# Colima Control Center - UI Wireframe 说明

## 总体视觉方向
- 暗黑模式
- 专业运维控制台风格
- 卡片化布局
- 高密度信息但保持清晰层级
- 少表格，多卡片、状态块、趋势图、操作区
- 技术实现默认面向 **单文件 HTML + Vue 3 + Tailwind CSS + ECharts**
- 所有页面优先服务于“修复 5 个核心痛点”而不是堆功能

---

## 页面 1：Dashboard

### 顶部 Header
- 左侧：产品名 `Colima Control Center`
- 中部：当前环境标签 `colima / omxl-only / local`
- 右侧：刷新按钮、自动轮询开关、最近刷新时间

### 第一屏布局
#### 第一行：6 张关键状态卡
- Colima Status
- Docker Context
- omxl Health
- Worker Health
- Acceptance Result
- Alerts Summary

#### 第二行：资源与趋势
- CPU / Memory / Disk 资源卡
- 容器数量统计卡
- 最近异常趋势图

#### 第三行：快捷操作区
- Refresh All
- Run Health Check
- Run Acceptance
- Open Containers

---

## 页面 2：Containers

### 顶部过滤区
- 搜索框
- 状态筛选
- 分类筛选（worker / sandbox / test / other）
- 卡片视图 / 表格视图切换

### 容器卡片结构
每张卡片包含：
- 容器名
- 镜像名
- 状态徽章
- 运行时长
- CPU / Memory 用量
- 端口映射
- 操作按钮：Start / Stop / Restart / Logs

### 异常态表现
- exited：灰红卡片
- unhealthy：红色描边
- unknown：黄色描边
- running：绿色状态点

---

## 页面 3：Storage
- Docker system df 概览卡
- 镜像占用 Top N 图表
- 容器占用 Top N 图表
- 数据盘使用率进度条
- 回收建议提示卡

---

## 页面 4：Network
- Docker network 列表卡
- 容器端口映射表
- omxl 访问链路说明图
- host.docker.internal 路径说明卡

---

## 页面 5：Health
- omxl 健康卡
- worker 健康矩阵
- acceptance 结果卡
- 最近失败原因区
- 手动触发按钮区

---

## 页面 6：Logs（可选）
- 左侧容器列表
- 右侧日志面板
- 顶部 tail 数量切换
- 错误关键词高亮

---

## 首页布局优先级
### 第一优先级
- 让用户一眼看到系统好不好

### 第二优先级
- 让用户一眼找到异常点在哪

### 第三优先级
- 让用户无需回终端即可完成低风险处理

---

## 与 5 个核心修复目标的对应关系
1. Dashboard 收口分散命令与状态
2. 自动刷新与汇总卡替代手工检查
3. Health + Overview 形成统一健康总览
4. Containers 页提供低门槛可视操作
5. 暗黑卡片化控制台提升整体视觉体验

---

## 结论
UI wireframe 的目标不是“好看而已”，而是：
**让用户少开终端、少切页面、少查命令、少靠记忆。**
