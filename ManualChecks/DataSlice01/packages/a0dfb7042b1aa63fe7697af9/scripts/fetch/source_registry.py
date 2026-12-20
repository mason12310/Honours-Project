from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SourceSpec:
    name: str
    group: str
    url: str
    artifact_name: str
    default_extension: str
    trust_tier: str
    fetch_mode: str
    description: str


_SOURCE_SPECS = [
    SourceSpec(
        name="shfe_notices",
        group="exchange",
        url="https://www.shfe.com.cn/",
        artifact_name="notices",
        default_extension=".html",
        trust_tier="S",
        fetch_mode="html",
        description="SHFE official notices homepage.",
    ),
    SourceSpec(
        name="ine_warehouse_receipt_daily",
        group="exchange",
        url="https://www.ine.cn/",
        artifact_name="warehouse_receipt_daily",
        default_extension=".html",
        trust_tier="A",
        fetch_mode="html",
        description="INE official warehouse receipt daily entry.",
    ),
    SourceSpec(
        name="czce_warehouse_receipt_daily",
        group="exchange",
        url="https://www.czce.com.cn/cn/jysj/cdrb/H077003010index_1.htm",
        artifact_name="warehouse_receipt_daily",
        default_extension=".html",
        trust_tier="A",
        fetch_mode="html",
        description="CZCE official warehouse receipt daily page.",
    ),
    SourceSpec(
        name="gfex_warehouse_receipt_daily",
        group="exchange",
        url="https://www.gfex.com.cn/gfex/cdrb/hqsj_tjsj.shtml",
        artifact_name="warehouse_receipt_daily",
        default_extension=".html",
        trust_tier="A",
        fetch_mode="html",
        description="GFEX official warehouse receipt daily page.",
    ),
    SourceSpec(
        name="dce_warehouse_receipt_daily",
        group="exchange",
        url="https://www.dce.com.cn/dalianshangpin/xqsj/tjsj26/rtj/cdrb/index.html",
        artifact_name="warehouse_receipt_daily",
        default_extension=".html",
        trust_tier="A",
        fetch_mode="html",
        description="DCE official warehouse receipt daily page.",
    ),
    SourceSpec(
        name="eia_wpsr",
        group="macro",
        url="https://www.eia.gov/petroleum/supply/weekly/",
        artifact_name="wpsr",
        default_extension=".html",
        trust_tier="A",
        fetch_mode="html",
        description="EIA Weekly Petroleum Status Report page.",
    ),
    SourceSpec(
        name="cftc_cot",
        group="macro",
        url="https://www.cftc.gov/MarketReports/CommitmentsofTraders/index.htm",
        artifact_name="cot",
        default_extension=".html",
        trust_tier="A",
        fetch_mode="html",
        description="CFTC Commitments of Traders page.",
    ),
    SourceSpec(
        name="usda_wasde_history",
        group="macro",
        url="https://www.usda.gov/historical-wasde-report-data-0",
        artifact_name="wasde_history",
        default_extension=".html",
        trust_tier="A",
        fetch_mode="html",
        description="USDA historical WASDE report data page.",
    ),
    SourceSpec(
        name="opec_momr",
        group="macro",
        url="https://www.opec.org/monthly-oil-market-report.html",
        artifact_name="monthly_oil_market_report",
        default_extension=".html",
        trust_tier="A",
        fetch_mode="html",
        description="OPEC monthly oil market report page.",
    ),
]

_SOURCE_INDEX = {spec.name: spec for spec in _SOURCE_SPECS}


def list_sources() -> list[SourceSpec]:
    return list(_SOURCE_SPECS)


def get_source_spec(name: str) -> SourceSpec:
    try:
        return _SOURCE_INDEX[name]
    except KeyError as exc:
        raise KeyError(f"Unknown source: {name}") from exc
