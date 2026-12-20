#!/usr/bin/env python3
"""iFind 高频序列 — 分钟级行情 + 技术指标"""
import sys, os, json, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from client import IFindClient, IFindError, make_output, make_error

def main():
    parser = argparse.ArgumentParser(description="iFind 高频序列")
    parser.add_argument("--codes", required=True, help="证券代码，逗号分隔")
    parser.add_argument("--indicators", required=True, help="指标，逗号分隔 (如 open,high,low,close,MACD)")
    parser.add_argument("--start", required=True, help="开始时间 (YYYY-MM-DD HH:mm:ss)")
    parser.add_argument("--end", required=True, help="结束时间 (YYYY-MM-DD HH:mm:ss)")
    parser.add_argument("--interval", default="1", help="分钟周期: 1/3/5/10/15/30/60 (默认 1)")
    parser.add_argument("--cps", default="no", help="复权方式 (默认 no)")
    parser.add_argument("--fill", default="Original", help="非交易间隔: Previous/Blank/Original/数值 (默认 Original)")
    parser.add_argument("--calculate", help='技术指标参数 JSON (如 \'{"MACD":"12,26,9,MACD"}\')')
    parser.add_argument("--limit-start", help="限定每日开始时间 (HH:mm:ss)")
    parser.add_argument("--limit-end", help="限定每日结束时间 (HH:mm:ss)")
    parser.add_argument("--base-date", help="复权基点日期 (YYYY-MM-DD)")
    parser.add_argument("--timeout", type=int, help="请求超时(秒)")
    args = parser.parse_args()

    params = {
        "codes": args.codes,
        "indicators": args.indicators,
        "starttime": args.start,
        "endtime": args.end,
    }
    fp = {"Interval": args.interval, "CPS": args.cps, "Fill": args.fill}
    if args.calculate:
        fp["calculate"] = json.loads(args.calculate)
    if args.limit_start:
        fp["Limitstart"] = args.limit_start
    if args.limit_end:
        fp["Limitend"] = args.limit_end
    if args.base_date:
        fp["BaseDate"] = args.base_date
    params["functionpara"] = fp

    try:
        client = IFindClient(timeout=args.timeout)
        body = client.post("high_frequency", params)
        print(json.dumps(make_output(body), ensure_ascii=False, indent=2))
    except IFindError as e:
        print(json.dumps(make_error(e.errorcode, e.errmsg), ensure_ascii=False, indent=2))
        sys.exit(1)

if __name__ == "__main__":
    main()
