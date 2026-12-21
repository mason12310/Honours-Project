---
name: ifind
description: Query iFinD (同花顺) financial data HTTP API for real-time quotes, historical OHLCV, high-frequency data, fundamentals, EDB macro indicators, fund valuations, trade dates, stock screening, and announcements. Use when user asks about 同花顺, iFinD, A股行情, 实时行情, 历史行情, 高频数据, 分钟线, 基本面数据, 财务指标, 宏观经济, EDB, 基金估值, 交易日历, 选股, 公告查询, 专题报表, 期权行情, 期货行情, 技术指标, MACD, KDJ, RSI, BOLL, 资金流, 主力资金, 涨跌幅, 成交量, 盘口数据, 复权, 市盈率, 市净率, ROE.
---

# iFinD HTTP API Skill

通过 Python CLI 脚本调用同花顺 iFinD 量化数据接口，覆盖 17 个 API 功能。

## 前置条件

1. 环境变量 `IFIND_REFRESH_TOKEN` 必须已设置（系统环境变量或当前 shell session）
2. Python 3.10+ 已安装
3. 脚本位于 `skills/ifind/scripts/` 目录

## 数据量注意事项

- 每周基础数据上限 500 万条，报价数据上限 1.5 亿条，EDB 数据上限 500 万条
- 单条高频/快照命令最多 200 万条数据
- 单条基础数据命令最多 20 万条
- 单条历史行情命令最多 200 万条
- 查询前建议先用 `data_volume.py` 检查剩余配额
- QPS 限制: 10 请求/秒 (client.py 已内置节流)

## 功能一览表

| # | 功能 | 脚本 | API 端点 | 指标类型 |
|---|------|------|----------|----------|
| 1 | 认证管理 | auth.py | get_access_token | — |
| 2 | 实时行情 | realtime.py | real_time_quotation | 可穷举 |
| 3 | 历史行情 | history.py | cmd_history_quotation | 可穷举 |
| 4 | 高频序列 | high_frequency.py | high_frequency | 可穷举 + 技术指标 |
| 5 | 日内快照 | snapshot.py | snap_shot | 可穷举 |
| 6 | 基础数据 | basic_data.py | basic_data_service | 不可穷举 (indipara) |
| 7 | 日期序列 | date_sequence.py | date_sequence | 不可穷举 (indipara) |
| 8 | EDB 经济数据库 | edb.py | edb_service | 不可穷举 |
| 9 | 专题报表 | data_pool.py | data_pool | 不可穷举 |
| 10 | 智能选股 | stock_picking.py | smart_stock_picking | — |
| 11 | 基金估值(分钟) | fund_valuation.py minute | fund_valuation | 可穷举 |
| 12 | 基金估值(日) | fund_valuation.py daily | final_fund_valuation | 可穷举 |
| 13 | 交易日历查询 | trade_dates.py query | get_trade_dates | — |
| 14 | 日期偏移 | trade_dates.py offset | get_trade_dates | — |
| 15 | 数据量查询 | data_volume.py | get_data_volume | — |
| 16 | 错误信息查询 | error_query.py | get_error_message | — |
| 17 | 代码转换 | thscode.py | get_thscode | — |
| — | 公告查询 | report_query.py | report_query | — |

---

## 1. 认证管理 (auth.py)

获取或刷新 iFinD access_token。Token 自动缓存到临时文件，有效期 7 天（6 天内自动复用）。

```bash
# 查看当前 token 状态
python skills/ifind/scripts/auth.py

# 强制刷新 token
python skills/ifind/scripts/auth.py --refresh
```

---

## 2. 实时行情 (realtime.py)

获取最新价、盘口、资金流等实时数据。

**参数**:
- `--codes` (必填): 证券代码，逗号分隔
- `--indicators` (必填): 指标，逗号分隔
- `--pricetype`: 仅债券，1=全价 2=净价

```bash
# 获取股票实时行情
python skills/ifind/scripts/realtime.py --codes "300033.SZ,600030.SH" --indicators "latest,changeRatio,volume,amount"

# 获取期权 Greeks
python skills/ifind/scripts/realtime.py --codes "10007645.SH" --indicators "latest,impliedVolatility,delta,gamma,vega,theta"

# 获取资金流
python skills/ifind/scripts/realtime.py --codes "300033.SZ" --indicators "mainNetInflow,largeNetInflow,bigNetInflow,middleNetInflow,smallNetInflow"
```

指标参考: `references/indicators-realtime.md`

---

## 3. 历史行情 (history.py)

获取日/周/月级别 OHLCV、复权价、估值指标等。

**参数**:
- `--codes` (必填): 证券代码
- `--indicators` (必填): 指标
- `--start` (必填): 开始日期 YYYY-MM-DD
- `--end` (必填): 结束日期 YYYY-MM-DD
- `--interval`: D/W/M/Q/S/Y (默认 D)
- `--cps`: 复权方式 1-7 (默认 1=不复权)
- `--fill`: Previous/Blank/Omit (默认 Previous)
- `--currency`: MHB/GHB/RMB/YSHB
- `--base-date`: 复权基点日期

```bash
# 日线 OHLCV
python skills/ifind/scripts/history.py --codes "300033.SZ" --indicators "open,close,high,low,volume" --start 2025-01-01 --end 2025-04-10

# 周线前复权
python skills/ifind/scripts/history.py --codes "600030.SH" --indicators "close,volume" --start 2024-01-01 --end 2025-04-10 --interval W --cps 2

# ETF 净值
python skills/ifind/scripts/history.py --codes "510300.SH" --indicators "netAssetValue,accumulatedNAV" --start 2025-01-01 --end 2025-04-10
```

指标参考: `references/indicators-history.md`

---

## 4. 高频序列 (high_frequency.py)

分钟级行情 + 技术指标。

**参数**:
- `--codes` (必填): 证券代码
- `--indicators` (必填): 指标
- `--start` (必填): 开始时间 YYYY-MM-DD HH:mm:ss
- `--end` (必填): 结束时间 YYYY-MM-DD HH:mm:ss
- `--interval`: 1/3/5/10/15/30/60 分钟 (默认 1)
- `--cps`: 复权方式 (默认 no)
- `--fill`: Previous/Blank/Original (默认 Original)
- `--calculate`: 技术指标参数 JSON
- `--limit-start` / `--limit-end`: 限定每日时间范围

```bash
# 5分钟 OHLCV
python skills/ifind/scripts/high_frequency.py --codes "300033.SZ" --indicators "open,close,volume" --start "2025-04-10 09:30:00" --end "2025-04-10 15:00:00" --interval 5

# 带 MACD 技术指标
python skills/ifind/scripts/high_frequency.py --codes "300033.SZ" --indicators "close,MACD" --start "2025-04-10 09:30:00" --end "2025-04-10 15:00:00" --interval 5 --calculate '{"MACD":"12,26,9,MACD"}'

# 带 KDJ 指标
python skills/ifind/scripts/high_frequency.py --codes "300033.SZ" --indicators "close,KDJ" --start "2025-04-10 09:30:00" --end "2025-04-10 15:00:00" --interval 15 --calculate '{"KDJ":"9,3,3,K"}'
```

指标参考: `references/indicators-high-frequency.md`

---

## 5. 日内快照 (snapshot.py)

Tick 级逐笔行情（3秒粒度）。注意：起止日期必须是同一天。

**参数**:
- `--codes` (必填): 证券代码
- `--indicators` (必填): 指标
- `--start` (必填): 开始时间
- `--end` (必填): 结束时间

```bash
python skills/ifind/scripts/snapshot.py --codes "300033.SZ" --indicators "latest,volume,bid1,ask1,bidSize1,askSize1" --start "2025-04-10 09:30:00" --end "2025-04-10 09:35:00"
```

指标参考: `references/indicators-snapshot.md`

---

## 6. 基础数据 (basic_data.py)

财务/基本面指标快照。使用 indipara JSON 格式，指标数以万计。

> **Agent 注意**: 基础数据指标无法穷举。如果用户需要查询特定财务指标但不知道 indicator 英文名，请建议用户在 iFind 超级命令终端中搜索，或参考常用指标示例。

**参数**:
- `--codes` (必填): 证券代码
- `--indipara` (必填): 指标参数 JSON 数组

```bash
# 查询 ROE
python skills/ifind/scripts/basic_data.py --codes "300033.SZ" --indipara '[{"indicator":"ths_roe_stock","indiparams":["20241231"]}]'

# 查询总市值
python skills/ifind/scripts/basic_data.py --codes "300033.SZ,600030.SH" --indipara '[{"indicator":"ths_market_value_stock","indiparams":[""]}]'
```

---

## 7. 日期序列 (date_sequence.py)

按日期范围拉取指标时间序列。同样使用 indipara 格式。

> **Agent 注意**: 同基础数据，指标名需用户提供或在 iFind 超级命令中查询。

**参数**:
- `--codes` (必填): 证券代码
- `--indipara` (必填): 指标参数 JSON
- `--start` (必填): 开始日期
- `--end` (必填): 结束日期
- `--interval`: D/W/M/Q/S/Y (默认 D)
- `--days`: Tradedays/Alldays (默认 Tradedays)

```bash
python skills/ifind/scripts/date_sequence.py --codes "300033.SZ" --indipara '[{"indicator":"ths_total_equity_atoopc_stock","indiparams":["","100"]}]' --start 2024-01-01 --end 2024-12-31
```

---

## 8. EDB 经济数据库 (edb.py)

宏观经济指标查询（GDP、CPI、M2 等）。

> **Agent 注意**: 宏观指标代码数以万计，需用户提供或在 iFind 超级命令中搜索。

**参数**:
- `--indicators` (必填): 宏观指标代码，逗号分隔
- `--start` (必填): 开始日期
- `--end` (必填): 结束日期
- `--start-update-time` / `--end-update-time`: 按更新时间筛选

```bash
# 查询 GDP 分季累计值
python skills/ifind/scripts/edb.py --indicators "M001620326" --start 2024-01-01 --end 2024-12-31
```

---

## 9. 专题报表 (data_pool.py)

各类主题报表数据查询。

**参数**:
- `--reportname` (必填): 报表编码
- `--functionpara` (必填): 参数 JSON
- `--outputpara` (必填): 输出字段

```bash
python skills/ifind/scripts/data_pool.py --reportname "p03341" --functionpara '{"sdate":"20210421"}' --outputpara "p03341_f001:Y,p03341_f002:Y"
```

---

## 10. 智能选股 (stock_picking.py)

关键词搜索选股。**无次数/配额限制**，优先用于发现层。

**参数**:
- `--keyword` (必填): 搜索关键词
- `--type` (必填): 搜索类别 (如 stock)

```bash
python skills/ifind/scripts/stock_picking.py --keyword "个股热度" --type stock
```

### 适用场景

1. **概念/主题扫描**: 搜"CPO龙头""算力""机器人"等关键词，发现相关标的池
2. **情绪龙头定位**: 搜"XX龙头"获取市场当前资金情绪认同的标的（非市值龙头）
3. **题材发现**: 用模糊关键词发现新概念或冷门标签
4. **批量标的初筛**: 先用智能选股拉票池，再拿去 daily_basic 等接口拉详细数据，节省配额
5. **多概念交叉**: 返回结果含概念标签列表，可人工/程序筛选多概念交叉标的

### 限制

- 返回的是**概念标签匹配**结果，不是按市值/流动性排序
- "龙头"标签反映的是短期情绪面和资金认同度（共振），不是基本面龙头
- 不返回财务数据、行情序列、估值指标
- 需要排序/筛选时，拿结果去 TuShare `daily_basic` 或 iFinD `realtime.py` 做二次加工

### 配合 TuShare 的典型流程

```
智能选股(发现票池) → TuShare ths_member(拉成分股) → daily_basic(市值+成交排序) → 龙头筛选
```

---

## 11-12. 基金估值 (fund_valuation.py)

分钟级和日度基金估值。

```bash
# 分钟级 — 仅最新
python skills/ifind/scripts/fund_valuation.py minute --codes "000001.OF" --outputpara "changeRatioValuation:Y,realTimeValuation:Y"

# 分钟级 — 时间区间
python skills/ifind/scripts/fund_valuation.py minute --codes "000001.OF" --outputpara "changeRatioValuation:Y" --latest 0 --begin-time "2025-04-10 09:30:00" --end-time "2025-04-10 15:00:00"

# 日度估值
python skills/ifind/scripts/fund_valuation.py daily --codes "000001.OF" --outputpara "finalValuation:Y,netAssetValue:Y,deviation:Y" --start 2025-01-01 --end 2025-04-10
```

指标参考: `references/indicators-fund.md`

---

## 13-14. 交易日历 (trade_dates.py)

查询交易日历和日期推算。

```bash
# 查询上交所 2025年4月交易日
python skills/ifind/scripts/trade_dates.py query --market 212001 --start 2025-04-01 --end 2025-04-30 --date-type 0 --period D --format 0

# 日期偏移 — 上交所向前推5个交易日
python skills/ifind/scripts/trade_dates.py offset --market 212001 --start 2025-04-10 --date-type 0 --period D --format 0 --offset -5 --output sequencedate
```

交易所代码参考: `references/market-codes.md`

---

## 15. 数据量查询 (data_volume.py)

查询账户剩余数据配额。

```bash
python skills/ifind/scripts/data_volume.py
```

---

## 16. 错误信息查询 (error_query.py)

查询错误码含义。

```bash
python skills/ifind/scripts/error_query.py --code -1202
```

错误码参考: `references/error-codes.md`

---

## 17. 代码转换 (thscode.py)

证券代码或简称转同花顺代码。

**参数**:
- `--seccode` 或 `--secname` (二选一): 证券代码或简称
- `--sectype` (必填): 证券类型 (如 001)
- `--market` (必填): 市场代码
- `--tradestatus` (必填): 0/1/2
- `--isexact` (必填): 0=模糊 1=精确

```bash
python skills/ifind/scripts/thscode.py --seccode "000001" --sectype "001" --market "212100" --tradestatus 0 --isexact 1
```

---

## 18. 公告查询 (report_query.py)

上市公司公告检索。

```bash
python skills/ifind/scripts/report_query.py --codes "300033.SZ" --outputpara "reportDate:Y,thscode:Y,secName:Y,reportTitle:Y" --report-type "901" --begin-date "2024-01-01" --end-date "2025-04-10"
```

---

## 通用输出格式

所有脚本输出统一 JSON 格式:

```json
{
  "success": true,
  "data": [...],
  "dataVol": 21,
  "perf": 25,
  "errorcode": 0,
  "errmsg": "success"
}
```

- `success`: 是否成功
- `data`: 返回数据（tables 或结构体）
- `dataVol`: 本次消耗数据量
- `perf`: 处理耗时(ms)
- `errorcode`: 0=成功，其他见 `references/error-codes.md`

---

## 常见用例

### 场景 1: 查看 ETF 当前行情和涨跌幅
```bash
python skills/ifind/scripts/realtime.py --codes "510300.SH,510050.SH,159915.SZ" --indicators "latest,changeRatio,volume,amount,turnoverRatio"
```

### 场景 2: 获取期权 IV 和 Greeks
```bash
python skills/ifind/scripts/realtime.py --codes "10007645.SH" --indicators "latest,impliedVolatility,delta,gamma,vega,theta,rho"
```

### 场景 3: 拉取历史数据做回测
```bash
python skills/ifind/scripts/history.py --codes "510300.SH" --indicators "open,close,high,low,volume,amount" --start 2024-01-01 --end 2025-04-10 --cps 2
```

### 场景 4: 获取分钟级行情 + MACD
```bash
python skills/ifind/scripts/high_frequency.py --codes "300033.SZ" --indicators "close,MACD" --start "2025-04-10 09:30:00" --end "2025-04-10 15:00:00" --interval 5 --calculate '{"MACD":"12,26,9,MACD"}'
```

### 场景 5: 查询宏观经济数据
```bash
python skills/ifind/scripts/edb.py --indicators "M001620326" --start 2023-01-01 --end 2024-12-31
```

### 场景 6: 检查本周数据配额
```bash
python skills/ifind/scripts/data_volume.py
```

### 场景 7: 查询交易日历
```bash
python skills/ifind/scripts/trade_dates.py query --market 212001 --start 2025-04-01 --end 2025-04-30 --date-type 0 --period D --format 0
```

### 场景 8: 查看主力资金流向
```bash
python skills/ifind/scripts/realtime.py --codes "300033.SZ" --indicators "mainNetInflow,largeNetInflow,bigNetInflow,retailNetInflow"
```

---

## 错误处理

脚本遇到错误时输出:
```json
{
  "success": false,
  "errorcode": -1202,
  "errmsg": "there are errors in your parameters,please have a check."
}
```

**常见错误及解决**:
- `-1010/-1300/-1301/-1302`: Token 失效 → `python auth.py --refresh`
- `-1202`: 参数错误 → 检查 codes/indicators 拼写
- `-4001`: 无数据 → 检查日期范围和代码是否正确
- `-4209`: 快照起止日期不同 → snapshot 必须同一天
- `-430x`: 数据量超限 → 缩小日期范围或代码数量
- `-4400`: QPS 超限 → client.py 已内置 10 QPS 节流，通常不会触发

详细错误码: `references/error-codes.md`
