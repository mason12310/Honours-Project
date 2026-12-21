# 公开数据自动化蓝图

## 1. 目标

这份蓝图不直接替代抓取器代码，而是定义一套以后可稳定落地的半自动研究数据架构，优先服务以下目标：

- 自动获取公开官方数据
- 留存原始文件，避免二次加工污染
- 让研究过程可追溯、可复核、可回滚
- 把公开源、授权源、线索池严格分层

适用范围：

- 中国商品期货官方交易所公开页面
- 国家统计局、海关总署、USDA、EIA、OPEC、CFTC 等公开报告
- 本地历史行情 CLI 的半自动接入

不适用范围：

- 绕过登录抓取付费页面
- 社区全量舆情抓取
- 把未经验证的二手消息直接自动入库

## 2. 总体原则

### 2.1 三层隔离

1. 公开官方直采层
2. 授权数据接入层
3. 低权限线索池

三层必须物理或至少逻辑隔离，不能混成一个“统一真相表”。

### 2.2 原始文件优先

所有自动抓取都先保存原始载荷，再做字段提取。

不要只保存最终表格，因为：

- 页面和字段会改版
- 研究员需要回溯原始口径
- 争议时需要审计证据链

### 2.3 版本和时间戳必须完整

每条记录至少保存：

- `source_name`
- `source_url`
- `fetched_at`
- `published_at`
- `content_hash`
- `parser_version`
- `raw_file_path`

### 2.4 结论入口必须带验证状态

结构化结果里必须有：

- `status`: `raw` / `parsed` / `verified`
- `trust_tier`: `S` / `A` / `B` / `C` / `D`
- `verification_note`

没有 `verified` 状态的数据，不自动进入研究主表。

## 3. 建议目录结构

如果后续在本仓库落实现，建议先按这个结构搭：

```text
finresearcher/
  data/
    raw/
      exchange/
      macro/
      overseas/
      market_cli/
    parsed/
      exchange/
      macro/
      overseas/
      market_cli/
    curated/
      facts/
      watchlists/
      clues/
  docs/
  skills/
    futures-fundamental-research/
      scripts/
        fetch/
        parse/
        verify/
```

说明：

- `raw/` 只放原始抓取结果
- `parsed/` 放字段提取结果
- `curated/facts/` 只放已验证事实
- `curated/clues/` 放媒体和社区线索，不得与事实表混放

## 4. 优先实现顺序

按难度和收益排序，建议这样做：

1. 交易所公告、仓单日报、库存周报
2. USDA、EIA、CFTC、OPEC 公开报告
3. 本地历史行情 CLI 结果缓存
4. 国家统计局和海关常用表
5. 授权产业库导入接口
6. 新闻事件流
7. 低权限线索池

## 5. 公开官方直采层

### 5.1 推荐优先源

| 类别 | 来源 | 典型数据 | 频率 | 优先级 |
| --- | --- | --- | --- | --- |
| 交易所 | SHFE / INE / CZCE / GFEX / DCE | 仓单、库存、日排名、结算参数、公告 | 日 / 周 / 不定期 | 最高 |
| 国内宏观 | 国家统计局、海关总署 | 宏观指标、进出口 | 月 / 季 | 高 |
| 海外公开报告 | USDA、EIA、OPEC、CFTC | 月度平衡、周度库存、资金持仓 | 周 / 月 | 高 |
| 外盘官方锚 | CME、ICE、LME | 合约规则、库存与仓储报告、产品手册 | 不定期 / 日 / 周 | 中高 |

### 5.2 推荐抓取粒度

| 来源类型 | 建议抓取频率 | 落盘方式 | 备注 |
| --- | --- | --- | --- |
| 交易所公告 | 每 30 到 60 分钟轮询 | 保存 HTML 或 PDF | 只抓列表页和详情页正文 |
| 仓单日报 | 每日收盘后一次 | 保存 HTML / XLS / CSV | 保留日期口径 |
| 库存周报 | 每周一次 | 保存原始报表 | 同时记录发布日期 |
| USDA / OPEC 月报 | 报告发布后一次 | 保存 PDF / XLS | 重点记录报告月份 |
| EIA / CFTC 周报 | 周更 | 保存原始表格 | 时区要统一 |
| 统计局 / 海关 | 月更 | 保存原始表格 | 指标代码要留存 |

### 5.3 官方直采最小字段规范

#### 公告类

```json
{
  "source_name": "shfe",
  "source_type": "announcement",
  "title": "",
  "source_url": "",
  "published_at": "",
  "fetched_at": "",
  "content_hash": "",
  "raw_file_path": "",
  "parser_version": "",
  "trust_tier": "S",
  "status": "parsed"
}
```

#### 表格类

```json
{
  "source_name": "czce",
  "dataset_name": "warehouse_receipt_daily",
  "trade_date": "",
  "contract": "",
  "metric_name": "",
  "metric_value": "",
  "unit": "",
  "source_url": "",
  "published_at": "",
  "fetched_at": "",
  "content_hash": "",
  "raw_file_path": "",
  "parser_version": "",
  "trust_tier": "A",
  "status": "parsed"
}
```

## 6. 授权数据接入层

适用于：

- Mysteel
- SMM
- 隆众
- 卓创
- 天下粮仓

原则：

- 优先终端导出、邮件推送、授权 API、人工上传
- 不写规避登录和反爬的脚本
- 同一数据必须保留口径说明和导出时间

最少字段：

- 供应商名称
- 数据名称
- 指标口径
- 统计周期
- 导出时间
- 使用许可说明

## 7. 低权限线索池

适用于：

- 财联社等快讯
- 期货日报网等媒体报道
- 微博、雪球、知乎、公众号、社群

落地原则：

- 只做摘录和索引
- 不做自动真伪判定
- 不自动进入主研究结论

建议字段：

- `source_channel`
- `author_or_account`
- `published_at`
- `headline`
- `summary`
- `original_url`
- `trust_tier`
- `verification_status`
- `related_symbols`

## 8. 验证与升级机制

### 8.1 状态机

```text
raw -> parsed -> verified
```

升级条件：

- `raw -> parsed`：字段提取成功
- `parsed -> verified`：被研究员或规则引擎复核通过

### 8.2 自动验证适合做什么

- 日期、字段完整性校验
- 数值格式和单位校验
- 与上一期相比是否出现异常跳变
- 与已知发布日历是否一致

### 8.3 不适合自动验证什么

- 政策含义解读
- 社区消息真伪
- 复杂产业口径映射
- “市场为什么涨跌”的叙事推断

## 9. 去重与审计

### 9.1 去重键

推荐组合：

- 公告：`source_name + title + published_at`
- 日报表：`source_name + dataset_name + trade_date + content_hash`
- 线索：`source_channel + author_or_account + published_at + headline`

### 9.2 审计要求

每次抓取保留：

- 抓取是否成功
- HTTP 状态或错误原因
- 原始文件路径
- 本次是否与上次内容相同
- 本次是否触发了解析异常

## 10. 与本地历史行情 CLI 的关系

`futures_history.py` 适合做：

- 历史价格与分位
- 月差和近远月对照
- 内外盘走势映射
- 成交量和持仓变化验证

不适合做：

- 仓单和交割
- 规则和风控公告
- 产业高频事实

建议做法：

- 保留原始 CSV 输出
- 同时记录命令参数
- 如果后续入库，保留 `market`, `symbol`, `interval`, `count`, `start`, `end`

## 11. 推荐的最小实现模块

如果下一步开始写脚本，建议按下面拆：

### 11.1 `fetch_exchange_public`

职责：

- 抓交易所公告列表
- 抓仓单日报和库存周报原始文件
- 留存原始 HTML / PDF / XLS

### 11.2 `parse_exchange_public`

职责：

- 抽取公告正文
- 解析仓单和库存表格
- 统一字段名和日期格式

### 11.3 `fetch_macro_public`

职责：

- 抓 USDA、EIA、OPEC、CFTC 等公开报表
- 按发布日历拉取，不盲目轮询

### 11.4 `ingest_market_cli`

职责：

- 调用本地历史行情 CLI
- 保存 CSV 和命令元信息

### 11.5 `verify_dataset`

职责：

- 完整性校验
- 异常跳变提示
- 生成“待人工复核”清单

当前仓库里已经落了第一版原始归档脚手架，位于 skill 目录下，可参考：

- `../scripts/fetch/README.md`
- `../scripts/fetch/list_sources.py`
- `../scripts/fetch/fetch_registered_source.py`
- `../scripts/fetch/fetch_public_url.py`
- `../scripts/fetch/market_cli.py`
- `../scripts/parse/parse_archived_html.py`
- `../scripts/verify/validate_json_file.py`

## 12. 初期不要做的事

- 不要一开始就追求全品种全覆盖
- 不要把付费源和公开源掺在同一抓取逻辑里
- 不要抓社区全文并试图自动做真假判断
- 不要把“解析成功”误当成“数据可信”
- 不要在没有原始文件留存的情况下只存结构化结果

## 13. 对 Skill 的使用要求

当用户问到：

- “这些数据怎么自动抓”
- “仓单和公告以后怎么落地”
- “哪些能写爬虫，哪些别碰”
- “原油和外盘公开报告怎么接”

应先引用本文件，回答至少四件事：

1. 数据分层
2. 推荐抓取顺序
3. 落盘和审计字段
4. 合规边界
