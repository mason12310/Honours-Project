#!/usr/bin/env python3
"""iFind 日期序列 — 按日期范围拉取指标时序 (indipara 格式)

指标数以万计，无法全部列举。如需查询特定指标，请先在 iFind 超级命令终端中搜索
指标英文名和参数，然后将结果传入 --indipara 参数。
"""
import sys, os, json, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from client import IFindClient, IFindError, make_output, make_error

def main():
    parser = argparse.ArgumentParser(
        description="iFind 日期序列 (indipara 格式)",
        epilog='示例: python date_sequence.py --codes "300033.SZ" --indipara \'[{"indicator":"ths_total_equity_atoopc_stock","indiparams":["","100"]}]\' --start 2023-01-01 --end 2024-12-31'
    )
    parser.add_argument("--codes", required=True, help="证券代码，逗号分隔")
    parser.add_argument("--indipara", required=True, help="指标参数 JSON 数组")
    parser.add_argument("--start", required=True, help="开始日期 (YYYY-MM-DD)")
    parser.add_argument("--end", required=True, help="结束日期 (YYYY-MM-DD)")
    parser.add_argument("--interval", default="D", help="周期: D/W/M/Q/S/Y (默认 D)")
    parser.add_argument("--days", default="Tradedays", help="日期类型: Tradedays/Alldays (默认 Tradedays)")
    parser.add_argument("--fill", default="Previous", help="非交易间隔: Previous/Blank (默认 Previous)")
    parser.add_argument("--timeout", type=int, help="请求超时(秒)")
    args = parser.parse_args()

    params = {
        "codes": args.codes,
        "indipara": json.loads(args.indipara),
        "startdate": args.start,
        "enddate": args.end,
    }
    fp = {}
    if args.interval != "D":
        fp["Interval"] = args.interval
    if args.days != "Tradedays":
        fp["Days"] = args.days
    if args.fill != "Previous":
        fp["Fill"] = args.fill
    if fp:
        params["functionpara"] = fp

    try:
        client = IFindClient(timeout=args.timeout)
        body = client.post("date_sequence", params)
        print(json.dumps(make_output(body), ensure_ascii=False, indent=2))
    except IFindError as e:
        print(json.dumps(make_error(e.errorcode, e.errmsg), ensure_ascii=False, indent=2))
        sys.exit(1)

if __name__ == "__main__":
    main()
