#!/usr/bin/env python3
"""iFind 基金估值 — 分钟级 + 日度估值 (子命令 minute/daily)"""
import sys, os, json, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from client import IFindClient, IFindError, make_output, make_error

def cmd_minute(args):
    params = {"codes": args.codes, "outputpara": args.outputpara}
    fp = {"onlyLastest": str(args.latest)}
    if args.latest == 0:
        if args.begin_time:
            fp["beginTime"] = args.begin_time
        if args.end_time:
            fp["endTime"] = args.end_time
    params["functionpara"] = fp
    return "fund_valuation", params

def cmd_daily(args):
    params = {"codes": args.codes, "outputpara": args.outputpara}
    fp = {}
    if args.start:
        fp["beginDate"] = args.start
    if args.end:
        fp["endDate"] = args.end
    params["functionpara"] = fp
    return "final_fund_valuation", params

def main():
    parser = argparse.ArgumentParser(description="iFind 基金估值")
    parser.add_argument("--timeout", type=int, help="请求超时(秒)")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_min = sub.add_parser("minute", help="分钟级估值")
    p_min.add_argument("--codes", required=True, help="基金代码 (如 000001.OF)")
    p_min.add_argument("--outputpara", required=True, help="输出字段 (如 changeRatioValuation:Y)")
    p_min.add_argument("--latest", type=int, default=1, help="1=仅最新 0=时间区间 (默认 1)")
    p_min.add_argument("--begin-time", help="开始时间 (YYYY-MM-DD HH:mm:ss)")
    p_min.add_argument("--end-time", help="结束时间 (YYYY-MM-DD HH:mm:ss)")

    p_day = sub.add_parser("daily", help="日度估值")
    p_day.add_argument("--codes", required=True, help="基金代码")
    p_day.add_argument("--outputpara", required=True, help="输出字段")
    p_day.add_argument("--start", help="开始日期 (YYYY-MM-DD)")
    p_day.add_argument("--end", help="结束日期 (YYYY-MM-DD)")

    args = parser.parse_args()
    endpoint, params = cmd_minute(args) if args.cmd == "minute" else cmd_daily(args)

    try:
        client = IFindClient(timeout=args.timeout)
        body = client.post(endpoint, params)
        print(json.dumps(make_output(body), ensure_ascii=False, indent=2))
    except IFindError as e:
        print(json.dumps(make_error(e.errorcode, e.errmsg), ensure_ascii=False, indent=2))
        sys.exit(1)

if __name__ == "__main__":
    main()
