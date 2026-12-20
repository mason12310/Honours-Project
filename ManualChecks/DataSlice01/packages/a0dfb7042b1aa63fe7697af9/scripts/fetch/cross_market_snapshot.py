from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from datetime import date
from pathlib import Path
from typing import Any, Callable

SKILL_SCRIPTS_ROOT = Path(__file__).resolve().parents[1]

if __package__ in (None, ""):
    sys.path.append(str(SKILL_SCRIPTS_ROOT))
    from fetch.fetch_public_url import fetch_url
else:
    from .fetch_public_url import fetch_url


FetchFn = Callable[[str, int], tuple[bytes, str | None]]

_HTML_DATE_PATTERNS = [
    re.compile(r"(?P<year>20\d{2})[-/.](?P<month>\d{1,2})[-/.](?P<day>\d{1,2})"),
    re.compile(r"(?P<year>20\d{2})年(?P<month>\d{1,2})月(?P<day>\d{1,2})日"),
]


@dataclass(frozen=True)
class CrossMarketSource:
    name: str
    label: str
    source_type: str
    access_mode: str
    horizontal_role: str
    coverage: str
    frequency: str
    probe_kind: str
    probe_url: str | None
    probe_field: str | None = None
    timestamp_field: str | None = None
    probe_date_from: str | None = None
    default_probe_date: str | None = None
    notes: str | None = None


_SOURCE_SPECS = [
    CrossMarketSource(
        name="shfe_daily_snapshot",
        label="SHFE 官方日频底座",
        source_type="official",
        access_mode="public",
        horizontal_role="baseline",
        coverage="SHFE 日行情/仓单可用日期",
        frequency="daily",
        probe_kind="json_field",
        probe_url="https://www.shfe.com.cn/data/tradedata/future/dailydata/stock_data_list.dat",
        probe_field="endDate",
        notes="公开版统一底座，可用于确认最新交易所日频日期。",
    ),
    CrossMarketSource(
        name="shfe_daily_kx",
        label="SHFE 官方日交易快讯",
        source_type="official",
        access_mode="public",
        horizontal_role="baseline",
        coverage="SHFE 日交易快讯",
        frequency="daily",
        probe_kind="report_json",
        probe_url="https://www.shfe.com.cn/data/tradedata/future/dailydata/kx{date}.dat",
        probe_field="report_date",
        timestamp_field="update_date",
        probe_date_from="shfe_daily_snapshot",
        default_probe_date="20260410",
        notes="用于确认最新官方行情快照是否可直接抓取。",
    ),
    CrossMarketSource(
        name="ine_daily_snapshot",
        label="INE 官方日频底座",
        source_type="official",
        access_mode="public",
        horizontal_role="baseline",
        coverage="INE 日行情/仓单可用日期",
        frequency="daily",
        probe_kind="json_field",
        probe_url="https://www.ine.cn/data/tradedata/future/dailydata/stock_data_list.dat",
        probe_field="endDate",
        notes="能源中心公开日频底座。",
    ),
    CrossMarketSource(
        name="ine_daily_kx",
        label="INE 官方日交易快讯",
        source_type="official",
        access_mode="public",
        horizontal_role="baseline",
        coverage="INE 日交易快讯",
        frequency="daily",
        probe_kind="report_json",
        probe_url="https://www.ine.cn/data/tradedata/future/dailydata/kx{date}.dat",
        probe_field="report_date",
        timestamp_field="update_date",
        probe_date_from="ine_daily_snapshot",
        default_probe_date="20260410",
        notes="用于确认最新官方行情快照是否可直接抓取。",
    ),
    CrossMarketSource(
        name="czce_daily_page",
        label="CZCE 官方日频页",
        source_type="official",
        access_mode="interactive",
        horizontal_role="baseline",
        coverage="CZCE 每日行情/仓单",
        frequency="daily",
        probe_kind="manual",
        probe_url="https://www.czce.com.cn/cn/jysj/mrhq/H077003001index_1.htm",
        notes="当前常受前端或反爬限制，默认列为人工核验。",
    ),
    CrossMarketSource(
        name="dce_delivery_portal",
        label="DCE 官方仓单/数据服务入口",
        source_type="official",
        access_mode="interactive",
        horizontal_role="baseline",
        coverage="DCE 仓单与数据服务",
        frequency="daily",
        probe_kind="manual",
        probe_url="https://digiwh.dce.com.cn/",
        notes="门户和客户端入口存在，但当前自动化链路默认不直抓。",
    ),
    CrossMarketSource(
        name="gfex_daily_page",
        label="GFEX 官方日频页",
        source_type="official",
        access_mode="interactive",
        horizontal_role="baseline",
        coverage="GFEX 日行情/仓单",
        frequency="daily",
        probe_kind="manual",
        probe_url="https://www.gfex.com.cn/gfex/rihq/hqsj_tjsj.shtml",
        notes="当前命令行环境常见 DNS/证书问题，默认列为人工核验。",
    ),
    CrossMarketSource(
        name="customs_stats_portal",
        label="海关统计查询门户",
        source_type="official",
        access_mode="interactive",
        horizontal_role="partial",
        coverage="进出口与国别维度查询",
        frequency="monthly",
        probe_kind="manual",
        probe_url="https://online.customs.gov.cn/ocportal/mySearch/",
        notes="入口公开，但商品级统计需要交互检索。",
    ),
    CrossMarketSource(
        name="nbs_release_index",
        label="国家统计局发布页",
        source_type="official",
        access_mode="public",
        horizontal_role="partial",
        coverage="工业生产、PPI/CPI 等宏观补充",
        frequency="monthly",
        probe_kind="html_latest_date",
        probe_url="https://www.stats.gov.cn/sj/zxfb/index_1.html",
        notes="适合补充宏观方向，不替代产业高频数据。",
    ),
    CrossMarketSource(
        name="casde_monthly_outlook",
        label="CASDE 农产品供需形势分析",
        source_type="official",
        access_mode="public",
        horizontal_role="partial",
        coverage="农产品月度供需展望",
        frequency="monthly",
        probe_kind="html_latest_date",
        probe_url="https://scs.moa.gov.cn/jcyj/",
        notes="只适用于农产品。",
    ),
    CrossMarketSource(
        name="mysteel_black_data",
        label="Mysteel 黑色高频库",
        source_type="commercial",
        access_mode="paid",
        horizontal_role="enhancer",
        coverage="黑色库存、发运、开工、成交",
        frequency="daily/weekly",
        probe_kind="manual",
        probe_url="https://www.mysteel.com/",
        notes="授权版增强层。",
    ),
    CrossMarketSource(
        name="smm_metals_data",
        label="SMM 有色高频库",
        source_type="commercial",
        access_mode="paid",
        horizontal_role="enhancer",
        coverage="有色库存、升贴水、开工",
        frequency="daily/weekly",
        probe_kind="manual",
        probe_url="https://www.smm.cn/",
        notes="授权版增强层。",
    ),
    CrossMarketSource(
        name="sci99_chem_data",
        label="卓创资讯 能化高频库",
        source_type="commercial",
        access_mode="paid",
        horizontal_role="enhancer",
        coverage="能化库存、装置、利润",
        frequency="daily/weekly",
        probe_kind="manual",
        probe_url="https://www.sci99.com/",
        notes="授权版增强层。",
    ),
    CrossMarketSource(
        name="oilchem_chem_data",
        label="隆众资讯 石化高频库",
        source_type="commercial",
        access_mode="paid",
        horizontal_role="enhancer",
        coverage="石化库存、装置、利润",
        frequency="daily/weekly",
        probe_kind="manual",
        probe_url="https://www.oilchem.net/",
        notes="授权版增强层。",
    ),
]


def list_cross_market_sources() -> list[CrossMarketSource]:
    return list(_SOURCE_SPECS)


def _normalize_compact_date(raw_value: str | None) -> str | None:
    if not raw_value:
        return None
    digits = re.sub(r"\D", "", raw_value)
    if len(digits) != 8:
        return None
    return f"{digits[:4]}-{digits[4:6]}-{digits[6:8]}"


def _normalize_compact_timestamp(raw_value: str | None) -> str | None:
    if not raw_value:
        return None
    parts = raw_value.strip().split()
    normalized_date = _normalize_compact_date(parts[0])
    if not normalized_date:
        return None
    if len(parts) == 1:
        return normalized_date
    return f"{normalized_date} {parts[1]}"


def _extract_latest_html_date(payload: bytes) -> str | None:
    html_text = payload.decode("utf-8", errors="ignore")
    found_dates: list[date] = []
    for pattern in _HTML_DATE_PATTERNS:
        for match in pattern.finditer(html_text):
            year = int(match.group("year"))
            month = int(match.group("month"))
            day = int(match.group("day"))
            try:
                found_dates.append(date(year, month, day))
            except ValueError:
                continue
    if not found_dates:
        return None
    return max(found_dates).isoformat()


def _resolve_probe_url(
    source: CrossMarketSource,
    *,
    known_dates: dict[str, str],
) -> str | None:
    if source.probe_url is None:
        return None
    if "{date}" not in source.probe_url:
        return source.probe_url

    probe_date = None
    if source.probe_date_from:
        probe_date = known_dates.get(source.probe_date_from)
    if probe_date is None:
        probe_date = _normalize_compact_date(source.default_probe_date)
    if probe_date is None:
        return None
    return source.probe_url.format(date=probe_date.replace("-", ""))


def probe_source_latest(
    source: CrossMarketSource,
    *,
    fetcher: FetchFn = fetch_url,
    timeout: int = 30,
    known_dates: dict[str, str] | None = None,
) -> dict[str, Any]:
    known_dates = known_dates or {}
    snapshot = {
        "name": source.name,
        "label": source.label,
        "source_type": source.source_type,
        "access_mode": source.access_mode,
        "horizontal_role": source.horizontal_role,
        "coverage": source.coverage,
        "frequency": source.frequency,
        "probe_url": _resolve_probe_url(source, known_dates=known_dates),
        "latest_verified_date": None,
        "latest_verified_at": None,
        "status": "manual" if source.probe_kind == "manual" else "pending",
        "notes": source.notes,
    }
    if source.probe_kind == "manual":
        return snapshot

    probe_url = snapshot["probe_url"]
    if not probe_url:
        snapshot["status"] = "missing_probe_url"
        return snapshot

    try:
        payload, content_type = fetcher(probe_url, timeout)
    except Exception as exc:  # pragma: no cover - exercised by real runtime
        snapshot["status"] = "error"
        snapshot["error"] = str(exc)
        return snapshot

    snapshot["content_type"] = content_type
    try:
        if source.probe_kind == "json_field":
            parsed = json.loads(payload.decode("utf-8"))
            latest_date = _normalize_compact_date(str(parsed.get(source.probe_field)))
            snapshot["latest_verified_date"] = latest_date
            snapshot["status"] = "verified" if latest_date else "unparsed"
            return snapshot

        if source.probe_kind == "report_json":
            parsed = json.loads(payload.decode("utf-8"))
            latest_date = _normalize_compact_date(str(parsed.get(source.probe_field)))
            latest_at = _normalize_compact_timestamp(
                str(parsed.get(source.timestamp_field))
            )
            snapshot["latest_verified_date"] = latest_date
            snapshot["latest_verified_at"] = latest_at
            snapshot["status"] = "verified" if latest_date else "unparsed"
            return snapshot

        if source.probe_kind == "html_latest_date":
            latest_date = _extract_latest_html_date(payload)
            snapshot["latest_verified_date"] = latest_date
            snapshot["status"] = "verified" if latest_date else "unparsed"
            return snapshot
    except Exception as exc:
        snapshot["status"] = "error"
        snapshot["error"] = str(exc)
        return snapshot

    snapshot["status"] = "unsupported_probe_kind"
    return snapshot


def build_cross_market_snapshot(
    *,
    include_paid: bool = False,
    fetcher: FetchFn = fetch_url,
    timeout: int = 30,
) -> list[dict[str, Any]]:
    snapshots: list[dict[str, Any]] = []
    known_dates: dict[str, str] = {}

    for source in list_cross_market_sources():
        if source.access_mode == "paid" and not include_paid:
            continue

        snapshot = probe_source_latest(
            source,
            fetcher=fetcher,
            timeout=timeout,
            known_dates=known_dates,
        )
        snapshots.append(snapshot)
        latest_date = snapshot.get("latest_verified_date")
        if latest_date:
            known_dates[source.name] = latest_date

    return snapshots


def _render_markdown(snapshot_rows: list[dict[str, Any]]) -> str:
    lines = [
        "| 名称 | 类型 | 接入 | 横向角色 | 最新可验证日期 | 状态 | 备注 |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for row in snapshot_rows:
        lines.append(
            "| {label} | {source_type} | {access_mode} | {horizontal_role} | "
            "{latest_verified_date} | {status} | {notes} |".format(
                label=row["label"],
                source_type=row["source_type"],
                access_mode=row["access_mode"],
                horizontal_role=row["horizontal_role"],
                latest_verified_date=row.get("latest_verified_date") or "",
                status=row["status"],
                notes=row.get("notes") or "",
            )
        )
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Build a public-source cross-market snapshot with latest verifiable dates."
    )
    parser.add_argument("--include-paid", action="store_true")
    parser.add_argument("--format", choices=["json", "markdown"], default="json")
    parser.add_argument("--timeout", type=int, default=30)
    args = parser.parse_args()

    snapshot_rows = build_cross_market_snapshot(
        include_paid=args.include_paid,
        timeout=args.timeout,
    )
    if args.format == "markdown":
        print(_render_markdown(snapshot_rows))
        return 0

    print(json.dumps(snapshot_rows, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
