# Colima Control Center - Design Tokens

## 设计目标
设计 token 必须服务于：
- 暗黑风格
- 高可读性
- 状态一眼可见
- 专业运维控制台气质
- 适配单文件 HTML + Vue 3 + Tailwind CSS + ECharts 的轻量实现路径
- 让前端能快速围绕 5 个核心痛点完成高一致性页面落地

---

## 1. 颜色系统
### 背景色
- `bg.canvas = #0B1020`
- `bg.surface = #121A2B`
- `bg.elevated = #182235`
- `bg.panel = #0F1728`

### 文本色
- `text.primary = #E6EDF7`
- `text.secondary = #9FB0C7`
- `text.muted = #6E7F98`

### 边框色
- `border.default = #22314A`
- `border.strong = #314766`

### 状态色
- `state.success = #22C55E`
- `state.warning = #F59E0B`
- `state.danger = #EF4444`
- `state.info = #3B82F6`
- `state.neutral = #64748B`

### 图表辅助色
- `chart.blue = #60A5FA`
- `chart.green = #34D399`
- `chart.yellow = #FBBF24`
- `chart.red = #F87171`
- `chart.purple = #A78BFA`

---

## 2. 圆角
- `radius.sm = 8px`
- `radius.md = 12px`
- `radius.lg = 16px`
- `radius.xl = 20px`

---

## 3. 阴影
- `shadow.card = 0 8px 24px rgba(0,0,0,0.28)`
- `shadow.modal = 0 12px 36px rgba(0,0,0,0.36)`

---

## 4. 间距
- `space.xs = 4px`
- `space.sm = 8px`
- `space.md = 12px`
- `space.lg = 16px`
- `space.xl = 24px`
- `space.2xl = 32px`

---

## 5. 字体
- `font.family = Inter, SF Pro Display, system-ui, sans-serif`
- `font.size.caption = 12px`
- `font.size.body = 14px`
- `font.size.subheading = 18px`
- `font.size.heading = 24px`
- `font.size.hero = 32px`

---

## 6. 组件规范
### 状态卡
- 深色面板
- 顶部标题
- 中部核心指标
- 底部状态说明
- 左侧可加状态色条

### 容器卡片
- 左侧状态点
- 中部容器信息
- 右侧操作按钮组
- 异常态采用红/黄描边

### 按钮
#### 主按钮
- 蓝色背景，用于主要控制动作

#### 成功按钮
- 绿色背景，用于 start / run health

#### 危险按钮
- 红色背景，用于 stop / destructive action

#### 次按钮
- 深灰背景，用于 logs / details

---

## 7. 交互态
- hover：边框提亮 + 背景轻微提升
- active：按钮压下效果
- disabled：降低对比度并禁止点击
- loading：右侧显示 spinner

---

## 8. 布局规范
- 顶部固定状态栏
- 主区采用 12 栏栅格
- 首屏卡片优先 3~6 块整齐排布
- 容器页支持卡片/表格双模式

---

## 9. 状态映射
- Running -> 绿色
- Exited -> 灰色
- Unhealthy -> 红色
- Warning -> 黄色
- Processing -> 蓝色

---

## 10. 视觉关键词
- 稳定
- 冷静
- 专业
- 清晰
- 可控
- 高级

---

## 结论
Design tokens 的目的不是装饰，而是：
**让状态、风险、操作优先级都能被用户瞬间识别。**
