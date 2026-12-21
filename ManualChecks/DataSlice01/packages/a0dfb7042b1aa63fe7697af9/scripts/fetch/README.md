# Public Fetch Scripts

这组脚本是公开数据自动化蓝图的第一版落地，目标是：

- 归档公开官方页面和报告
- 归档本地历史行情 CLI 的 CSV 结果
- 解析典型 HTML 页面为结构化 JSON
- 对归档元数据和解析结果做基础校验
- 为后续解析、验证、入库保留原始文件和元数据

当前实现只使用 Python 标准库。

## 1. 可用脚本

### 1.1 列出已注册公开源

```bash
python3 skills/futures-fundamental-research/scripts/fetch/list_sources.py
python3 skills/futures-fundamental-research/scripts/fetch/fetch_registered_source.py --list
```

### 1.2 构建全市场公开版来源快照

```bash
python3 skills/futures-fundamental-research/scripts/fetch/cross_market_snapshot.py --format markdown
python3 skills/futures-fundamental-research/scripts/fetch/cross_market_snapshot.py --format json
python3 skills/futures-fundamental-research/scripts/fetch/cross_market_snapshot.py --include-paid
```

用途：

- 输出全市场横向扫描的数据源分层
- 区分 `baseline / partial / enhancer`
- 对可自动核验的公开源探测 `最新可验证日期`
- 对交互式或付费源标记为 `manual`

状态说明：

- `verified`：脚本已成功探测到最新日期
- `manual`：当前需要人工或授权终端核验
- `error`：当前运行环境未能完成联网探测

### 1.3 抓取已注册公开源

```bash
python3 skills/futures-fundamental-research/scripts/fetch/fetch_registered_source.py ine_warehouse_receipt_daily
python3 skills/futures-fundamental-research/scripts/fetch/fetch_registered_source.py eia_wpsr
```

默认把原始文件和元数据写到：

```text
data/raw/<group>/<source_name>/<published_at>/
```

### 1.4 抓取任意公开 URL

```bash
python3 skills/futures-fundamental-research/scripts/fetch/fetch_public_url.py \
  "https://www.eia.gov/petroleum/supply/weekly/" \
  --group macro \
  --source-name eia \
  --artifact-name wpsr
```

### 1.5 归档本地历史行情 CLI 输出

```bash
python3 skills/futures-fundamental-research/scripts/fetch/market_cli.py intl hf_OIL 1d --count 300
python3 skills/futures-fundamental-research/scripts/fetch/market_cli.py domestic rb2509 1d --count 300
```

默认依赖的行情脚本路径为：

```text
skills/futures-fundamental-research/scripts/futures_history.py
```

如果路径不同，可自行传：

```bash
python3 skills/futures-fundamental-research/scripts/fetch/market_cli.py domestic rb2509 1d --count 300 \
  --cli-path /your/path/futures_history.py
```

### 1.6 解析已归档 HTML

```bash
python3 skills/futures-fundamental-research/scripts/parse/parse_archived_html.py \
  warehouse_receipt \
  /path/to/raw.html \
  --source-name ine_warehouse_receipt_daily \
  --source-url https://www.ine.cn/example.html \
  --trade-date 2026-04-11 \
  --output /path/to/parsed.json
```

```bash
python3 skills/futures-fundamental-research/scripts/parse/parse_archived_html.py \
  report_page \
  /path/to/eia.html \
  --source-name eia_wpsr \
  --source-url https://www.eia.gov/petroleum/supply/weekly/ \
  --output /path/to/eia.json
```

### 1.7 校验归档和解析结果

校验归档元数据：

```bash
python3 skills/futures-fundamental-research/scripts/verify/validate_json_file.py archive_metadata /path/to/meta.json
```

校验解析后的数据行：

```bash
python3 skills/futures-fundamental-research/scripts/verify/validate_json_file.py dataset_rows /path/to/parsed.json
```

校验重复键：

```bash
python3 skills/futures-fundamental-research/scripts/verify/validate_json_file.py dataset_rows /path/to/parsed.json \
  --duplicate-key trade_date \
  --duplicate-key row_data.品种 \
  --duplicate-key row_data.仓库
```

## 2. 当前已注册来源

- `shfe_notices`
- `ine_warehouse_receipt_daily`
- `czce_warehouse_receipt_daily`
- `gfex_warehouse_receipt_daily`
- `dce_warehouse_receipt_daily`
- `eia_wpsr`
- `cftc_cot`
- `usda_wasde_history`
- `opec_momr`

## 3. 产出内容

每次归档都会生成两类文件：

- 原始文件：HTML / CSV / 其他原始载荷
- 元数据 JSON：记录 `source_url`、`published_at`、`fetched_at`、`content_hash`、`status` 等字段

## 4. 设计边界

当前版本是“原始归档层”，不是完整数据平台。

已经具备：

- 原始文件落盘
- 元数据留痕
- 官方源注册表
- 本地历史行情 CLI 归档
- HTML 报告页和表格页的最小解析能力
- 元数据和数据行的基础校验

还未具备：

- 定时任务和调度
- 数据库写入
- 付费产业数据接入
- 复杂页面适配和多交易所定制解析
- 更强的数值、口径和时序校验规则

## 5. 合规边界

- 只适合公开官方页面和本地 CLI
- 不绕过登录抓取付费数据
- 不对社区和评论内容做全量自动抓取
- 不把未验证的媒体或社交信息自动升级为事实层
