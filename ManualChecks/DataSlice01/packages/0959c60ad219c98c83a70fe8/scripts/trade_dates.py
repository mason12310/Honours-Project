#!/usr/bin/env python3
"""iFind 日期查询 + 偏移 — 交易日历查询和日期推算 (子命令 query/offset)"""
import sys, os, json, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from client import IFindClient, IFindError, make_output, make_error

def cmd_query(args):
    fp = {
        "mode": str(args.mode),
        "dateType": str(args.date_type),
        "period": args.period,
        "dateFormat": str(args.format),
    }
    if args.periodnum:
        fp["periodnum"] = str(args.periodnum)
    params = {
        "marketcode": args.market,
        "functionpara": fp,
        "startdate": args.start,
        "enddate": args.end,
    }
    return params

def cmd_offset(args):
    fp = {
        "dateType": str(args.date_type),
        "period": args.period,
        "dateFormat": str(args.format),
        "offset": str(args.offset),
        "output": args.output,
    }
    if args.periodnum:
        fp["periodnum"] = str(args.periodnum)
    params = {
        "marketcode": args.market,
        "functionpara": fp,
        "startdate": args.start,
    }
    return params

def main():
    parser = argparse.ArgumentParser(description="iFind 日期查询/偏移")
    parser.add_argument("--timeout", type=int, help="请求超时(秒)")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_q = sub.add_parser("query", help="查询交易日历")
    p_q.add_argument("--market", required=True, help="交易所代码 (如 212001=上交所)")
    p_q.add_argument("--start", required=True, help="开始日期")
    p_q.add_argument("--end", required=True, help="结束日期")
    p_q.add_argument("--date-type", type=int, required=True, help="0=交易日 1=日历日")
    p_q.add_argument("--period", required=True, help="D/W/M/Q/S/Y")
    p_q.add_argument("--format", type=int, required=True, help="0=YYYY-MM-DD 1=YYYY/MM/DD 2=YYYYMMDD")
    p_q.add_argument("--mode", type=int, default=1, help="1=日期 2=数目 (默认 1)")
    p_q.add_argument("--periodnum", type=int, help="时间周期偏移 (如 1=正数第1日 -1=倒数第1日)")

    p_o = sub.add_parser("offset", help="日期偏移")
    p_o.add_argument("--market", required=True, help="交易所代码")
    p_o.add_argument("--start", required=True, help="基准日期")
    p_o.add_argument("--date-type", type=int, required=True, help="0=交易日 1=日历日")
    p_o.add_argument("--period", required=True, help="D/W/M/Q/S/Y")
    p_o.add_argument("--format", type=int, required=True, help="0/1/2 日期格式")
    p_o.add_argument("--offset", type=int, required=True, help="前推(负)/后推(正)")
    p_o.add_argument("--output", required=True, help="sequencedate/singledate")
    p_o.add_argument("--periodnum", type=int, help="时间周期内偏移")

    args = parser.parse_args()
    params = cmd_query(args) if args.cmd == "query" else cmd_offset(args)

    try:
        client = IFindClient(timeout=args.timeout)
        body = client.post("get_trade_dates", params)
        print(json.dumps(make_output(body), ensure_ascii=False, indent=2))
    except IFindError as e:
        print(json.dumps(make_error(e.errorcode, e.errmsg), ensure_ascii=False, indent=2))
        sys.exit(1)

if __name__ == "__main__":
    main()
