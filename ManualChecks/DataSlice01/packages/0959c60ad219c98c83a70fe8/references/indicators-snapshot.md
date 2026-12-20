# iFinD 日内快照指标 (snap_shot)

## 股票指标

### 行情

| 指标名 | 说明 |
|--------|------|
| tradeDate | 交易日期 |
| tradeTime | 交易时间 |
| preClose | 前收盘价 |
| open | 开盘价 |
| high | 最高价 |
| low | 最低价 |
| latest | 现价 |
| amt | 成交额 (单笔) |
| vol | 成交量 (单笔) |
| amount | 累计成交额 |
| volume | 累计成交量 |
| tradeNum | 成交次数 |

### 盘口 (买卖10档)

| 指标名 | 说明 |
|--------|------|
| bid1 ~ bid10 | 买1价 ~ 买10价 |
| ask1 ~ ask10 | 卖1价 ~ 卖10价 |
| bidSize1 ~ bidSize10 | 买1量 ~ 买10量 |
| askSize1 ~ askSize10 | 卖1量 ~ 卖10量 |

### 其他

| 指标名 | 说明 |
|--------|------|
| avgBuyPrice | 均买价 |
| avgSellPrice | 均卖价 |
| totalBuyVolume | 总买量 |
| totalSellVolume | 总卖量 |
| dealDirection | 成交方向 (仅当日有效，股票/期货/期权) |
| dealtype | 成交性质 (仅当日有效，期货/期权) |

## 注意事项

- 起始日期和结束日期必须是同一天 (否则返回错误码 -4209)
- 时间格式: `YYYY-MM-DD HH:mm:ss`
