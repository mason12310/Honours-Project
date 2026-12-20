#!/usr/bin/env python3
"""iFind EDB 经济数据库 — 宏观经济指标查询

指标代码数以万计，如需查询特定指标代码，请在 iFind 超级命令终端中搜索。
"""
import sys, os, json, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from client import IFindClient, IFindError, make_output, make_error

def main():
    parser = argparse.ArgumentParser(description="iFind EDB 经济数据库")
    parser.add_argument("--indicators", required=True, help="宏观指标代码，逗号分隔 (如 M001620326)")
    parser.add_argument("--start", required=True, help="开始日期 (YYYY-MM-DD)")
    parser.add_argument("--end", required=True, help="结束日期 (YYYY-MM-DD)")
    parser.add_argument("--start-update-time", help="更新起始时间筛选 (YYYY-MM-DD HH:mm:ss)")
    parser.add_argument("--end-update-time", help="更新截止时间筛选 (YYYY-MM-DD HH:mm:ss)")
    parser.add_argument("--timeout", type=int, help="请求超时(秒)")
    args = parser.parse_args()

    params = {
        "indicators": args.indicators,
        "startdate": args.start,
        "enddate": args.end,
    }
    if args.start_update_time or args.end_update_time:
        fp = {}
        if args.start_update_time:
            fp["startrtime"] = args.start_update_time
        if args.end_update_time:
            fp["endrtime"] = args.end_update_time
        params["functionpara"] = fp

    try:
        client = IFindClient(timeout=args.timeout)
        body = client.post("edb_service", params)
        print(json.dumps(make_output(body), ensure_ascii=False, indent=2))
    except IFindError as e:
        print(json.dumps(make_error(e.errorcode, e.errmsg), ensure_ascii=False, indent=2))
        sys.exit(1)

if __name__ == "__main__":
    main()
