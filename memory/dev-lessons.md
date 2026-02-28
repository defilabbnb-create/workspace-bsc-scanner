# 开发经验 - 从 lowcap 项目带过来的教训

## Python 工程规范
- 高可调性：参数外置、配置驱动，能改配置就不改代码
- 强隔离：模块之间松耦合，一个板块出问题不能拖垮整体
- 容错优先：单模块崩溃不影响主流程，要有降级和兜底
- 不要巨石文件：拆清楚，职责单一
- 禁止 bare except — 必须 except Exception 并 log.warning
- 异步优先，模块松耦合，单点故障不扩散

## 数据严谨性
- 数据对比必须同口径、同维度、同时间跨度
- 不要让用户去验证，自己验证完确认没问题再汇报
- SQL 列名写之前先 PRAGMA table_info 确认，不靠记忆
- INSERT 语句必须包含目标表所有关键字段
- 外部 API 返回的 ts 可能是 ISO 字符串，写 DB 前必须转为统一格式
- 取数据用最新值（ORDER BY ts DESC LIMIT 1），不用 MAX() 聚合历史极端值

## 网络与环境
- curl 测试本地服务必须加 --noproxy "*"（Shadowrocket 代理会拦截 localhost）
- GitHub/外部 API 需走代理
- 子进程 stderr 不能写 /dev/null，必须写日志文件

## 自动化运维
- launchd 有 KeepAlive 的服务只用 launchctl stop/start
- 推送逻辑只能有一个出口，不能多处各推各的
- 大 DataFrame 操作必须子进程隔离（fork→退出→内存归还）
- scheduler 所有任务都走子进程，不在主进程跑重计算

## 代码修改安全
- sed 批量替换后必须逐个 py_compile 验证
- 特别注意 import 顺序（sys.path.insert 必须在 from src.xxx 之前）
- 改前 wc -l 记录，改后对比
- 检测规则会匹配到自身代码，必须排除检测脚本

## 推送纪律
- 推送前问"值得打断用户吗？"
- 拦截不推 TG、小额退出不推
- 信号存储先查重（symbol+ts），防重复行

## SQLite 专项
- WAL 模式适合读多写少
- PK 设计: 只需最新值的表不要包含时间戳
- DB 定期清理（tickers 3天/depth 7天/>2GB VACUUM）

## 教训铁律
- 每条教训必须对应一个代码改动，不能只写文档
- 同样的错不犯第二次
- 犯错后复盘：是数据问题、逻辑问题、还是认知盲区？
