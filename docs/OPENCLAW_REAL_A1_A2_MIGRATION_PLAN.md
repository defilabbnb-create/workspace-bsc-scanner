# OpenClaw Fleet 真实独立 A1/A2 部署切换方案

## 目标
把当前 `a1-test` / `a2-test` 从 **本机共享宿主的模拟测试实例**，切换成 **真正独立机器** 的 OpenClaw Fleet 节点，消除以下共享风险：

- 共享宿主 CPU / 内存 / 磁盘
- 共享宿主 Docker / Colima
- 共享宿主 VPN / 代理污染
- 共享宿主 loopback / 端口复用风险
- 共享宿主 OpenClaw 安全基线耦合

---

## 当前状态认定
当前：
- `local-main`：本机主控制机
- `a1-test`：本机共享宿主的模拟测试机
- `a2-test`：本机共享宿主的模拟测试机

当前这两个测试机适合：
- 多实例联调
- Fleet 状态页 / 聊天页 / Infra 页联调
- session forwarding 验证
- API 契约验证

当前这两个测试机不适合直接代表：
- 真实跨物理机隔离
- 独立公网出口验证
- 独立宿主冲突验证
- 真正生产前的多机容灾结论

---

## 迁移目标拓扑

### 方案 A：最推荐
- `local-main`：本机控制台 / 主调度端
- `a1-real`：独立第二台机器
- `a2-real`：独立第三台机器

要求：
- 每台机器独立操作系统
- 每台机器独立 OpenClaw Gateway / Node
- 每台机器独立数据目录
- 每台机器独立出口网络
- 每台机器独立 API 端口 / 域名 / 反代

### 方案 B：次优
- `local-main`：本机控制台
- `a1-real`：独立虚拟机
- `a2-real`：另一台独立虚拟机

要求：
- 虚拟机网络独立
- 不共享宿主代理
- 不复用同一 state 文件
- 不共用同一 Docker namespace

---

## 切换步骤

### 第 1 步：在真实 A1 主机部署 OpenClaw
在真实 A1 上完成：
1. 安装 OpenClaw
2. 配置独立 gateway
3. 配置独立 node
4. 配置独立 model provider
5. 验证 `openclaw status`
6. 验证 A1 可独立访问公网 / 模型服务 / Fleet API

### 第 2 步：部署 Fleet API
在真实 A1 上运行：
```bash
bash scripts/bootstrap_openclaw_fleet_remote.sh
```
或直接运行：
```bash
OPENCLAW_FLEET_MACHINE_ID=a1-real \
OPENCLAW_FLEET_MACHINE_NAME='A1 Real Machine' \
OPENCLAW_FLEET_MACHINE_ROLE=test \
OPENCLAW_FLEET_MACHINE_OWNER=remote \
OPENCLAW_FLEET_MACHINE_TAGS='a1,test,real,dedicated-host' \
OPENCLAW_FLEET_PROVIDER_BASE_URL='http://127.0.0.1:8765' \
OPENCLAW_FLEET_PORT=8765 \
bash scripts/run_openclaw_fleet_api.sh
```

### 第 3 步：给 A1 配反向代理 / 域名
建议：
- `a1-fleet.example.com`
- `a2-fleet.example.com`

生成 nginx 配置模板：
```bash
bash scripts/render_openclaw_fleet_nginx.sh
```

### 第 4 步：在 local-main 更新 Fleet 机器清单
把 `config/openclaw_fleet_machines.json` 中的：
- `a1-test`
- `a2-test`

替换成：
- `a1-real`
- `a2-real`

并更新：
- `api_base`
- `gateway_url`
- `dashboard_url`
- `tags`

示例标签：
```json
["a1", "test", "real", "dedicated-host"]
```

### 第 5 步：验证真实独立性
必须分别验证：
1. A1/A2 与本机 IP 出口是否独立
2. A1/A2 是否不受本机代理影响
3. A1/A2 是否不共享本机 Docker/Colima
4. A1/A2 的 state/session 是否独立
5. A1/A2 的 OpenClaw 安全审计是否独立
6. 本机关闭时，A1/A2 是否仍可继续存活

---

## 切换完成判定标准
满足以下条件才算真正切换完成：

- `local-main` 停止后，`a1-real` 仍能工作
- `a1-real` 停止后，不影响 `a2-real`
- `a1-real` 与 `local-main` 不共享端口
- `a1-real` 与 `local-main` 不共享状态文件
- `a1-real` 与 `local-main` 不共享代理出口污染
- Fleet Console 中明确显示 `real / dedicated-host`

---

## 当前建议
在当前阶段：
- 保留 `a1-test` / `a2-test` 作为模拟联调环境
- 不把它们当作真实独立测试机结论依据
- 后续新增 `a1-real` / `a2-real` 作为正式迁移目标

---

## 命名建议
为避免混淆，推荐后续统一命名：

- `local-main`
- `a1-sim`
- `a2-sim`
- `a1-real`
- `a2-real`

这样页面上能一眼区分：
- 哪些是模拟机
- 哪些是共享宿主
- 哪些是真实独立机器
