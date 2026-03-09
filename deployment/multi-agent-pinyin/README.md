# 多角色拼音版部署说明

## 目录说明
- `docker-compose.yml`：五个 worker 的初版编排
- `config/<role>/openclaw.json`：每个角色独立配置
- `prompts/prompt-*.md`：每个角色独立系统提示词
- `projects/demo-project/`：示例项目目录

## 角色命名
- `chanpin`：产品经理
- `sheji`：设计
- `houduan`：后端
- `qianduan`：前端
- `ceshi`：测试

## 部署步骤
1. 准备基础目录：
   - `state/chanpin` `state/sheji` `state/houduan` `state/qianduan` `state/ceshi`
   - `config/chanpin` `config/sheji` `config/houduan` `config/qianduan` `config/ceshi`
2. 给每个角色放入独立 `openclaw.json`
3. 确认宿主机 oMLX 可访问：`http://127.0.0.1:8000/v1/models`
4. 启动：`docker compose up -d`
5. 逐个验收：
   - `worker-chanpin` → 最小回复
   - `worker-houduan` → 写 `02_houduan/`
   - `worker-qianduan` → 写 `03_qianduan/`
   - `worker-ceshi` → 写 `04_ceshi/`
6. 最后再接入真实任务闭环

## 必须遵守
- 只有宿主机持有外部 channel token
- 所有 worker 独立 state / port / auth token
- Git 管长期记忆，任务运行态不要只放 Git
- 测试不过不准进入上线链路
