# 半自动研究模板

## 1. 定位

本模板用于把本地历史行情 CLI 接到研究流程里，形成三类半自动盘面分析：

- 单品种历史分位
- 近远月对照
- 外盘映射

目标不是让行情替代基本面，而是让盘面验证、期限结构和外盘传导更快、更稳定。

默认优先使用 CSV，因为：

- token 更省
- 对大模型更友好
- 足够支撑绝大多数分位、走势、价差和传导分析

只有在需要程序化二次处理、字段映射或复杂计算时，才切换到 `--format json`。

## 2. 使用前提

先明确四件事：

1. 研究对象：品种、合约、市场
2. 时间框架：日内、1-3 周、1-3 月
3. 目标问题：历史分位、月差结构还是外盘传导
4. 证据边界：行情只能验证盘面，不替代供需、库存和交割数据

## 3. 模板一：单品种历史分位

适用于：

- 用户问“这个合约现在处于什么历史位置”
- 判断当前上涨或下跌是否已经过度
- 需要结合历史波动和成交变化做盘面验证

### 3.1 推荐命令

国内合约：

```bash
python3 skills/futures-fundamental-research/scripts/futures_history.py domestic rb2509 1d --count 300
```

外盘合约：

```bash
python3 skills/futures-fundamental-research/scripts/futures_history.py intl hf_OIL 1d --count 300
```

### 3.2 默认读法

至少看：

- 最新收盘价在近 300 根日线中的相对位置
- 最近 20 / 60 根 K 线趋势方向
- 成交量是否放大
- open_interest 若存在，是否与趋势共振

### 3.3 输出模板

```markdown
【历史分位】
- 使用命令：...
- 样本：近 300 根日线，CSV
- 当前价格位置：低位 / 中位 / 高位 / 极端区间
- 近期趋势：20 日偏强 / 60 日偏强 / 趋势转弱
- 成交与持仓：放量增仓 / 放量减仓 / 缩量整理
- 盘面结论：该位置支持继续顺势 / 不支持盲目追涨杀跌
- 约束：这只能说明盘面位置，不能单独证明供需逻辑
```

## 4. 模板二：近远月对照

适用于：

- 判断近月与远月是否交易同一逻辑
- 辅助识别月差扭曲、近月孤岛和结构性风险
- 给“做近月 / 做远月 / 做跨期 / 观望”提供盘面证据

### 4.1 推荐命令

近月：

```bash
python3 skills/futures-fundamental-research/scripts/futures_history.py domestic rb2509 1d --count 180
```

远月：

```bash
python3 skills/futures-fundamental-research/scripts/futures_history.py domestic rb2601 1d --count 180
```

需要看事件冲击时，再补分钟线：

```bash
python3 skills/futures-fundamental-research/scripts/futures_history.py domestic rb2509 30m --count 160
python3 skills/futures-fundamental-research/scripts/futures_history.py domestic rb2601 30m --count 160
```

### 4.2 默认读法

至少看：

- 近月和远月涨跌方向是否一致
- 近月是否明显强于远月
- 成交和持仓是否集中在近月
- 近月走势是否脱离主叙事

### 4.3 输出模板

```markdown
【近远月对照】
- 使用命令：...
- 对照合约：近月 ... vs 远月 ...
- 样本：近 180 根日线，CSV
- 相对强弱：近月更强 / 远月更强 / 基本同步
- 结构解读：近月在交易现货和交割，还是整条曲线都在交易同一供需逻辑
- 风险提示：若近月显著偏强，不能直接用远月平衡表做近月空头
- 下一步验证：仓单、有效预报、月差、基差
```

## 5. 模板三：外盘映射

适用于：

- 原油、有色、油脂油料等外盘影响强的品种
- 看外盘冲击是否已传导到内盘
- 判断用户说的“外盘大涨，内盘一定涨”是否成立

### 5.1 推荐命令

内盘：

```bash
python3 skills/futures-fundamental-research/scripts/futures_history.py domestic sc2509 1d --count 240
```

对应外盘：

```bash
python3 skills/futures-fundamental-research/scripts/futures_history.py intl hf_OIL 1d --count 240
```

有色示例：

```bash
python3 skills/futures-fundamental-research/scripts/futures_history.py domestic cu2509 1d --count 240
python3 skills/futures-fundamental-research/scripts/futures_history.py intl hf_CAD 1d --count 240
```

### 5.2 默认读法

至少看：

- 外盘与内盘方向是否一致
- 传导是同步、滞后还是失灵
- 内盘是否明显弱于外盘
- 外盘上涨是否只反映情绪，而非真实传导

### 5.3 输出模板

```markdown
【外盘映射】
- 使用命令：...
- 内外盘组合：... vs ...
- 样本：近 240 根日线，CSV
- 联动状态：同步 / 滞后 / 分化
- 传导判断：外盘冲击已传导 / 部分传导 / 未有效传导
- 原因候选：汇率、进口利润、国内库存、需求、基差结构
- 约束：外盘强不自动等于内盘多头成立
```

## 6. 推荐工作流

对外盘影响强的国内品种，建议按这个顺序：

1. 跑单品种历史分位
2. 跑近远月对照
3. 跑外盘映射
4. 再回到基本面、库存、仓单和交割数据做综合判断

这样可以避免：

- 只看基本面，不看盘面结构
- 只看外盘，不看内盘传导
- 只看近月，不看远月定价

## 7. 何时切换 JSON

默认不要切 JSON。只有这些场景才用：

- 你要程序化计算历史分位
- 你要自己做价差、收益率或波动率
- 你要把结果喂给其他脚本
- 你需要保留字段并做结构化解析

否则，CSV 更适合直接给大模型读。

## 8. 输出纪律

- 必须在结论里写明用了哪条 CLI 命令
- 必须写明样本数和周期
- 必须说明行情证据能支持什么，不能支持什么
- 不能把历史走势直接写成供需原因
- 不能因为外盘大涨，就跳过汇率、进口利润、库存和基差验证
