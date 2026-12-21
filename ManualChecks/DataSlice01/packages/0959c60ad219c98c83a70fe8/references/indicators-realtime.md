# iFinD 实时行情指标 (real_time_quotation)

## 通用指标

| 指标名 | 说明 |
|--------|------|
| tradeDate | 交易日期 |
| tradeTime | 交易时间 |
| preClose | 前收盘价 |
| open | 开盘价 |
| high | 最高价 |
| low | 最低价 |
| latest | 最新价 |
| latestAmount | 现额 |
| latestVolume | 现量 |
| avgPrice | 均价 |
| change | 涨跌 |
| changeRatio | 涨跌幅 |
| upperLimit | 涨停价 |
| downLimit | 跌停价 |
| amount | 成交额 |
| volume | 成交量 |
| turnoverRatio | 换手率 |
| sellVolume | 内盘 |
| buyVolume | 外盘 |

## 股票专用

### 基本面

| 指标名 | 说明 |
|--------|------|
| totalBidVol | 委买十档总量 |
| totalAskVol | 委卖十档总量 |
| totalShares | 总股本 |
| totalCapital | 总市值 |
| pb | 市净率 |
| pe_ttm | 市盈率TTM |
| pbr_lf | 市净率LF |
| mv | 流通市值 |
| vol_ratio | 量比 |
| committee | 委比 |
| commission_diff | 委差 |
| swing | 振幅 |
| riseDayCount | 连涨天数 |
| suspensionFlag | 停牌标志 |
| tradeStatus | 交易状态 |

### 涨跌幅

| 指标名 | 说明 |
|--------|------|
| chg_1min | 1分钟涨跌幅 |
| chg_3min | 3分钟涨跌幅 |
| chg_5min | 5分钟涨跌幅 |
| chg_5d | 5日涨跌幅 |
| chg_10d | 10日涨跌幅 |
| chg_20d | 20日涨跌幅 |
| chg_60d | 60日涨跌幅 |
| chg_120d | 120日涨跌幅 |
| chg_250d | 250日涨跌幅 |
| chg_year | 年初至今涨跌幅 |

### 盘口 (买卖10档)

| 指标名 | 说明 |
|--------|------|
| bid1 ~ bid10 | 买1价 ~ 买10价 |
| ask1 ~ ask10 | 卖1价 ~ 卖10价 |
| bidSize1 ~ bidSize10 | 买1量 ~ 买10量 |
| askSize1 ~ askSize10 | 卖1量 ~ 卖10量 |
| avgBuyPrice | 均买价 |
| avgSellPrice | 均卖价 |
| totalBuyVolume | 总买量 |
| totalSellVolume | 总卖量 |

### 成交

| 指标名 | 说明 |
|--------|------|
| lastest_price | 最新成交价 |
| transClassification | 成交分类 |
| transTimes | 成交次数 |
| af_backward | 后复权因子(分红方案计算) |

### 资金流

| 指标名 | 说明 |
|--------|------|
| mainInflow | 主力流入金额 |
| mainOutflow | 主力流出金额 |
| mainNetInflow | 主力净流入金额 |
| retailInflow | 散户流入金额 |
| retailOutflow | 散户流出金额 |
| retailNetInflow | 散户净流入金额 |
| largeInflow | 超大单流入金额 |
| largeOutflow | 超大单流出金额 |
| largeNetInflow | 超大单净流入金额 |
| bigInflow | 大单流入金额 |
| bigOutflow | 大单流出金额 |
| bigNetInflow | 大单净流入金额 |
| middleInflow | 中单流入金额 |
| middleOutflow | 中单流出金额 |
| middleNetInflow | 中单净流入金额 |
| smallInflow | 小单流入金额 |
| smallOutflow | 小单流出金额 |
| smallNetInflow | 小单净流入金额 |

### 主动/被动成交金额

| 指标名 | 说明 |
|--------|------|
| activeBuyLargeAmt | 主动买入特大单金额 |
| activeSellLargeAmt | 主动卖出特大单金额 |
| activeBuyMainAmt | 主动买入大单金额 |
| activeSellMainAmt | 主动卖出大单金额 |
| activeBuyMiddleAmt | 主动买入中单金额 |
| activeSellMiddleAmt | 主动卖出中单金额 |
| activeBuySmallAmt | 主动买入小单金额 |
| activeSellSmallAmt | 主动卖出小单金额 |
| possitiveBuyLargeAmt | 被动买入特大单金额 |
| possitiveSellLargeAmt | 被动卖出特大单金额 |
| possitiveBuyMainAmt | 被动买入大单金额 |
| possitiveSellMainAmt | 被动卖出大单金额 |
| possitiveBuyMiddleAmt | 被动买入中单金额 |
| possitiveSellMiddleAmt | 被动卖出中单金额 |
| possitiveBuySmallAmt | 被动买入小单金额 |
| possitiveSellSmallAmt | 被动卖出小单金额 |

### 主动/被动成交量

| 指标名 | 说明 |
|--------|------|
| activeBuyLargeVol | 主动买入特大单量 |
| activeSellLargeVol | 主动卖出特大单量 |
| activeBuyMainVol | 主动买入大单量 |
| activeSellMainVol | 主动卖出大单量 |
| activeBuyMiddleVol | 主动买入中单量 |
| activeSellMiddleVol | 主动卖出中单量 |
| activeBuySmallVol | 主动买入小单量 |
| activeSellSmallVol | 主动卖出小单量 |
| possitiveBuyLargeVol | 被动买入特大单量 |
| possitiveSellLargeVol | 被动卖出特大单量 |
| possitiveBuyMainVol | 被动买入大单量 |
| possitiveSellMainVol | 被动卖出大单量 |
| possitiveBuyMiddleVol | 被动买入中单量 |
| possitiveSellMiddleVol | 被动卖出中单量 |
| possitiveBuySmallVol | 被动买入小单量 |
| possitiveSellSmallVol | 被动卖出小单量 |

### 主买/主卖汇总

| 指标名 | 说明 |
|--------|------|
| activebuy_volume | 主买总量 |
| activesell_volume | 主卖总量 |
| activebuy_amt | 主买总额 |
| activesell_amt | 主卖总额 |

### 盘后交易

| 指标名 | 说明 |
|--------|------|
| post_lastest | 盘后最新成交价 |
| post_latestVolume | 盘后现量 |
| post_volume | 盘后成交量 |
| post_amt | 盘后成交额 |
| post_dealnum | 盘后成交笔数 |

## 港股专用

| 指标名 | 说明 |
|--------|------|
| priceDiff | 买卖价差 |
| sharesPerHand | 每手股数 |
| expiryDate | 到期日 |
| tradeStatus | 交易状态 |

## 基金专用

| 指标名 | 说明 |
|--------|------|
| iopv | IOPV (净值估值) |
| premium | 折价 |

## 指数专用

| 指标名 | 说明 |
|--------|------|
| riseCount | 上涨家数 |
| fallCount | 下跌家数 |
| upLimitCount | 涨停家数 |
| downLimitCount | 跌停家数 |
| suspensionCount | 停牌家数 |
| pure_bond_value_cb | 纯债价值 |
| surplus_term | 剩余期限(天) |

## 期货/期权专用

| 指标名 | 说明 |
|--------|------|
| dealDirection | 成交方向 |
| dealtype | 成交性质 |

## 期权专用

| 指标名 | 说明 |
|--------|------|
| impliedVolatility | 隐含波动率 |
| historyVolatility | 历史波动率 |
| delta | Delta |
| gamma | Gamma |
| vega | Vega |
| theta | Theta |
| rho | Rho |
| pre_open_interest | 前持仓量 |
| pre_implied_volatility | 前隐含波动率 |
| volume_pcr_total | 成交量pcr (品种) |
| volume_pcr_month | 成交量pcr (同月) |

## functionpara 参数

| 名称 | Key | 说明 |
|------|-----|------|
| 报价类型 | pricetype | 1-全价 2-净价 (仅债券生效) |
