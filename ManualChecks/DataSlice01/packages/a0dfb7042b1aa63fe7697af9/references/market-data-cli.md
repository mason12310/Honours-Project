# 历史行情 CLI 接入

## 1. 定位

使用本地脚本获取国内外期货历史 K 线，用于盘面验证、期限结构、外盘锚定、历史分位和简单回测。

脚本路径：

`skills/futures-fundamental-research/scripts/futures_history.py`

该脚本是行情便利工具，不是交易所官方数据源。涉及精确结算价、最终持仓、交割和风控决策时，应再用交易所或正式行情终端复核。

## 2. 基本用法

```bash
python3 skills/futures-fundamental-research/scripts/futures_history.py MARKET SYMBOL DURATION [--count N]
python3 skills/futures-fundamental-research/scripts/futures_history.py MARKET SYMBOL DURATION [--format csv|json]
```

`MARKET` 必须显式指定：

- `domestic`：国内期货
- `intl`：外盘期货

`DURATION` 支持：

- 原始秒数
- `<n>m`
- `<n>h`
- `<n>d`

默认输出 CSV，应优先保持默认格式；只有在程序化处理或复杂计算时，才切换到 `--format json`。

## 3. 国内合约代码

国内期货使用新浪合约代码，通常为“品种 + 交割年月”：

```bash
python3 skills/futures-fundamental-research/scripts/futures_history.py domestic rb2509 5m --count 200
python3 skills/futures-fundamental-research/scripts/futures_history.py domestic V2609 2d --count 200
python3 skills/futures-fundamental-research/scripts/futures_history.py domestic au2506 1d --format json
```

脚本也接受可选 `nf_` 前缀，执行前会自动去掉。

## 4. 外盘合约代码

外盘建议使用 `hf_*` 代码，也接受去掉 `hf_` 的原始代码。

常用品种：

- `hf_CL`：纽约原油
- `hf_OIL`：布伦特原油
- `hf_GC`：纽约黄金
- `hf_SI`：纽约白银
- `hf_CAD`：伦铜
- `hf_AHD`：伦铝
- `hf_NID`：伦镍
- `hf_ZSD`：伦锌
- `hf_HG`：美铜
- `hf_S`：美国大豆
- `hf_SM`：美黄豆粉
- `hf_BO`：美黄豆油
- `hf_RS`：美国原糖
- `hf_CT`：美国棉花
- `hf_FEF`：新加坡铁矿石
- `hf_FCPO`：马棕油

示例：

```bash
python3 skills/futures-fundamental-research/scripts/futures_history.py intl hf_OIL 5m
python3 skills/futures-fundamental-research/scripts/futures_history.py intl hf_GC 1d --format json
python3 skills/futures-fundamental-research/scripts/futures_history.py intl hf_CAD 1d --count 300 --format json
```

## 5. 输出字段

默认不输出 `id` 字段。

常见字段：

- `datetime`
- `open`
- `high`
- `low`
- `close`
- `volume`
- `open_interest`
- `settlement_price`，如接口返回

若整批结果里的 `open_interest` 全部为 0，脚本不输出该列。

## 6. 使用场景

优先用于：

- 历史分位
- 近期波动率
- 主力和次主力走势对照
- 内外盘联动
- 外盘冲击后的内盘传导
- 盘面是否验证基本面
- 简单价差和收益率计算

不得用于替代：

- 仓单
- 有效预报
- 交割库存
- 产业库存
- 开工率
- 官方持仓排名

## 7. 调用前检查

1. 明确市场：`domestic` 或 `intl`
2. 明确合约：国内用新浪合约代码，外盘用 `hf_*`
3. 明确周期：日线用于趋势和分位，分钟线用于事件冲击和盘口节奏
4. 明确样本数：用 `--count` 控制
5. 明确输出：默认保留 CSV；需要机器处理时才用 `--format json`

## 8. 解释约束

- 行情只能证明价格、成交、持仓等盘面行为，不能直接证明供需原因
- 盘面验证与基本面冲突时，应先降低置信度，再寻找遗漏变量
- 外盘价格变化必须经过汇率、进口利润、库存和基差传导检查
- 如果 CLI 网络请求失败，不要编造数据；说明失败并要求用户提供数据或允许重试

如需把 CLI 直接嵌入研究流程，读取 `semi-automated-research-template.md`。
