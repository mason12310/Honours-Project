# iFinD 基金估值指标

## 分钟级估值 (fund_valuation)

### outputpara 字段

| 字段名称 | 中文说明 |
|----------|----------|
| changeRatioValuation | 估值涨跌幅 |
| realTimeValuation | 基金实时估值 |
| Deviation30TDays | 30交易日估算平均偏差(%) |
| rank | 最新估值涨跌幅排名 |

### functionpara 参数

| 名称 | Key | 说明 |
|------|-----|------|
| 仅返回最新估值 | onlyLastest | 1-仅返回最新估值 0-返回时间区间估值 (不可省略) |
| 开始时间 | beginTime | 当 onlyLastest=0 时使用 (YYYY-MM-DD HH:mm:ss) |
| 结束时间 | endTime | 当 onlyLastest=0 时使用 (YYYY-MM-DD HH:mm:ss) |

## 日度估值 (final_fund_valuation)

### outputpara 字段

| 字段名称 | 中文说明 |
|----------|----------|
| finalValuation | 日最终估值 |
| netAssetValue | 日实际净值 |
| deviation | 估值相对净值偏差率(%) |

### functionpara 参数

| 名称 | Key | 说明 |
|------|-----|------|
| 开始日期 | beginDate | YYYY-MM-DD |
| 截止日期 | endDate | YYYY-MM-DD |
