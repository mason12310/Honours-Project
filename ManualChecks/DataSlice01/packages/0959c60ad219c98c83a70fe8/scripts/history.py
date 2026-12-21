#!/usr/bin/env python3
"""iFind 历史行情 — OHLCV、复权、技术指标等"""
import sys, os, json, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from client import IFindClient, IFindError, make_output, make_error

def main():
    parser = argparse.ArgumentParser(description="iFind 历史行情")
    parser.add_argument("--codes", required=True, help="证券代码，逗号分隔")
    parser.add_argument("--indicators", required=True, help="指标，逗号分隔 (如 open,close,volume)")
    parser.add_argument("--start", required=True, help="开始日期 (YYYY-MM-DD)")
    parser.add_argument("--end", required=True, help="结束日期 (YYYY-MM-DD)")
    parser.add_argument("--interval", default="D", help="周期: D/W/M/Q/S/Y (默认 D)")
    parser.add_argument("--cps", default="1", help="复权方式: 1-7 (默认 1=不复权)")
    parser.add_argument("--fill", default="Previous", help="非交易间隔: Previous/Blank/Omit/数值 (默认 Previous)")
    parser.add_argument("--currency", help="货币: MHB/GHB/RMB/YSHB")
    parser.add_argument("--base-date", help="复权基点日期 (YYYY-MM-DD)")
    parser.add_argument("--timeout", type=int, help="请求超时(秒)")
    args = parser.parse_args()

    params = {
        "codes": args.codes,
        "indicators": args.indicators,
        "startdate": args.start,
        "enddate": args.end,
    }
    fp = {"Interval": args.interval, "CPS": args.cps, "Fill": args.fill}
    if args.currency:
        fp["Currency"] = args.currency
    if args.base_date:
        fp["BaseDate"] = args.base_date
    params["functionpara"] = fp

    try:
        client = IFindClient(timeout=args.timeout)
        body = client.post("cmd_history_quotation", params)
        print(json.dumps(make_output(body), ensure_ascii=False, indent=2))
    except IFindError as e:
        print(json.dumps(make_error(e.errorcode, e.errmsg), ensure_ascii=False, indent=2))
        sys.exit(1)

if __name__ == "__main__":
    main()
