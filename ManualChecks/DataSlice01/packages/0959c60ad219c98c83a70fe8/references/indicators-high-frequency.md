# iFinD 高频序列指标 (high_frequency)

## 基础指标

### 通用

| 指标名 | 说明 |
|--------|------|
| open | 开盘价 |
| high | 最高价 |
| low | 最低价 |
| close | 收盘价 |
| avgPrice | 均价 |
| volume | 成交量 |
| amount | 成交额 |
| change | 涨跌 |
| changeRatio | 涨跌幅 |
| turnoverRatio | 换手率 |
| sellVolume | 内盘 |
| buyVolume | 外盘 |
| changeRatio_accumulated | 涨跌幅(累计)，仅支持当天 |

### 资金流指标 (股票/同花顺指数)

| 指标名 | 说明 |
|--------|------|
| large_amt_timeline | 主力净流入金额(分时) |
| active_buy_large_volume | 主动买入特大单量 |
| active_sell_large_volume | 主动卖出特大单量 |
| active_buy_main_volume | 主动买入大单量 |
| active_sell_main_volume | 主动卖出大单量 |
| active_buy_middle_volume | 主动买入中单量 |
| active_sell_middle_volume | 主动卖出中单量 |
| possitive_buy_large_volume | 被动买入特大单量 |
| possitive_sell_large_volume | 被动卖出特大单量 |
| possitive_buy_main_volume | 被动买入大单量 |
| possitive_sell_main_volume | 被动卖出大单量 |
| possitive_buy_middle_volume | 被动买入中单量 |
| possitive_sell_middle_volume | 被动卖出中单量 |
| active_buy_large_amount | 主动买入特大单金额 |
| active_sell_large_amount | 主动卖出特大单金额 |
| active_buy_main_amount | 主动买入大单金额 |
| active_sell_main_amount | 主动卖出大单金额 |
| active_buy_middle_amount | 主动买入中单金额 |
| active_sell_middle_amount | 主动卖出中单金额 |
| possitive_buy_large_amount | 被动买入特大单金额 |
| possitive_sell_large_amount | 被动卖出特大单金额 |
| possitive_buy_main_amount | 被动买入大单金额 |
| possitive_sell_main_amount | 被动卖出大单金额 |
| possitive_buy_middle_amount | 被动买入中单金额 |
| possitive_sell_middle_amount | 被动卖出中单金额 |

### 期权/期货

| 指标名 | 说明 |
|--------|------|
| openInterest | 持仓量 |
| changeRatio_periodical | 涨跌幅(阶段)，期权专用 |

## 技术指标

使用技术指标时，需在 `functionpara.calculate` 中指定参数。格式: `{"指标名": "参数1,参数2,...,输出项"}`

### 趋势类

| 指标名 | 说明 | calculate 参数格式 |
|--------|------|-------------------|
| BBI | 多空指数 | `{周期1},{周期2},{周期3},{周期4}` |
| DDI | 方向标准离差指数 | `{周期1},{周期2},{平滑因子},{周期3},{DDI/ADDI/AD}` |
| DMA | 平均线差 | `{短周期},{长周期},{周期},{DDD/AMA}` |
| MA | 简单移动平均 | `{周期}` |
| EXPMA | 指数平均数 | `{周期}` |
| MACD | 指数平滑异同平均 | `{短周期},{长周期},{周期},{DIFF/DEA/MACD}` |
| MTM | 动力指标 | `{间隔周期},{周期},{MTM/MTMMA}` |
| PRICEOSC | 价格振荡指标 | `{短周期},{长周期}` |
| TRIX | 三重指数平滑平均 | `{周期1},{周期2},{TRIX/TRMA}` |

### 超买超卖类

| 指标名 | 说明 | calculate 参数格式 |
|--------|------|-------------------|
| BIAS | 乖离率 | `{周期}` |
| CCI | 顺势指标 | `{周期}` |
| DBCD | 异同离差乖离率 | `{周期1},{周期2},{周期3},{DBCD/MM}` |
| DPO | 区间震荡线 | `{周期1},{周期2},{DPO/MADPO}` |
| KDJ | 随机指标 | `{周期},{周期1},{周期2},{K/D/J}` |
| LWR | 威廉指标 | `{周期},{周期1},{周期2},{LWR1/LWR2}` |
| ROC | 变动速率 | `{间隔周期},{周期},{ROC/ROCMA}` |
| RSI | 相对强弱指标 | `{周期}` |
| SI | 摆动指标 | (无参数) |
| SRDM | 动向速度比率 | `{周期},{SRDM/ASRDM}` |
| VROC | 量变动速率 | `{周期}` |
| VRSI | 量相对强弱 | `{周期}` |
| WR | 威廉指标 | `{周期}` |

### 人气类

| 指标名 | 说明 | calculate 参数格式 |
|--------|------|-------------------|
| ARBR | 人气意愿指标 | `{周期},{AR/BR}` |
| CR | 能量指标 | `{周期}` |
| PSY | 心理指标 | `{周期1},{周期2},{PSY/MAPSY}` |
| VR | 成交量比率 | `{周期}` |

### 量价类

| 指标名 | 说明 | calculate 参数格式 |
|--------|------|-------------------|
| WAD | 威廉聚散指标 | `{周期},{WAD/MAWAD}` |
| MFI | 资金流向指标 | `{周期}` |
| OBV | 能量潮 | `{OBV/OBV_XZ}` |
| PVT | 量价趋势指标 | (无参数) |
| WVAD | 威廉变异离散量 | `{周期1},{周期2},{WVAD/MAWVAD}` |

### 通道类

| 指标名 | 说明 | calculate 参数格式 |
|--------|------|-------------------|
| BBIBOLL | 多空布林线 | `{周期},{宽带},{BBIBOLL/UPR/DWN}` |
| BOLL | 布林线 | `{周期},{宽带},{MID/UPPER/LOWER}` |
| CDP | 逆势操作 | `{CDP/AH/AL/NH/NL}` |
| ENV | ENV指标 | `{周期},{UPPER/LOWER}` |
| MIKE | 麦克指标 | `{周期},{WR/MR/SR/WS/MS/SS}` |

### 成交量类

| 指标名 | 说明 | calculate 参数格式 |
|--------|------|-------------------|
| LB | 量比 | `{周期}` |
| VMA | 量简单移动平均 | `{周期}` |
| VMACD | 量指数平滑异同平均 | `{短周期},{长周期},{周期},{DIFF/DEA/MACD}` |
| VOSC | 成交量震荡 | `{短周期},{长周期}` |
| TAPI | 加权指数成交值 | `{周期},{TAPI/MATAPI}` |
| VSTD | 成交量标准差 | `{周期}` |

### 其他类

| 指标名 | 说明 | calculate 参数格式 |
|--------|------|-------------------|
| ADTM | 动态买卖气指标 | `{周期},{周期1},{ADTM/MAADTM}` |
| MI | 动量指标 | `{周期},{A/MI}` |
| MICD | 异同离差动力指数 | `{周期},{周期1},{周期2},{DIF/MICD}` |
| RC | 变化率指数 | `{周期}` |
| RCCD | 异同离差变化率指数 | `{周期},{周期1},{周期2},{DIF/RCCD}` |
| SRMI | MI修正指标 | `{周期}` |
| DPTB | 大盘同步指标 | `{周期},{000001/000010/399001/000300}` |
| JDQS | 阶段强势指标 | `{周期},{000001/000010/399001/000300}` |
| JDRS | 阶段弱势指标 | `{周期},{000001/000010/399001/000300}` |
| ZDZB | 筑底指标 | `{周期},{周期1},{周期2},{B/D}` |
| ATR | 真实波幅 | `{周期},{TR/ATR}` |
| MASS | 梅丝线 | `{周期1},{周期2}` |
| STD | 标准差 | `{周期}` |
| VHF | 纵横指标 | `{周期}` |
| CVLT | 佳庆离散指标 | `{周期}` |

## functionpara 参数

| 名称 | Key | 可选值 | 默认值 |
|------|-----|--------|--------|
| 时间周期 | Interval | 1/3/5/10/15/30/60 (分钟) | 1 |
| 非交易间隔处理 | Fill | Previous/Blank/Original/具体数值 | Original |
| 复权方式 | CPS | no/backward1/forward3/backward3/forward2/backward2/forward4/backward4 | no |
| 时间戳格式 | Timeformat | BeiJingTime/LocalTime | BeiJingTime |
| 复权基点 | BaseDate | YYYY-MM-DD | 后复权按上市日，前复权按最新日 |
| 每日开始时间 | Limitstart | HH:mm:ss | (不限) |
| 每日结束时间 | Limitend | HH:mm:ss | (不限) |
| 技术指标参数 | calculate | JSON对象，key为指标名，value为参数字符串 | (无) |

### calculate 示例

```json
{
  "MACD": "12,26,9,MACD",
  "KDJ": "9,3,3,K",
  "DPTB": "7,000001",
  "OBV": "OBV_XZ",
  "SI": ""
}
```
