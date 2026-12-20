#!/usr/bin/env python3
"""iFind 日内快照 — Tick 级逐笔数据"""
import sys, os, json, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from client import IFindClient, IFindError, make_output, make_error

def main():
    parser = argparse.ArgumentParser(description="iFind 日内快照")
    parser.add_argument("--codes", required=True, help="证券代码，逗号分隔")
    parser.add_argument("--indicators", required=True, help="指标，逗号分隔 (如 open,high,low,latest)")
    parser.add_argument("--start", required=True, help="开始时间 (YYYY-MM-DD HH:mm:ss)")
    parser.add_argument("--end", required=True, help="结束时间 (YYYY-MM-DD HH:mm:ss)")
    parser.add_argument("--timeout", type=int, help="请求超时(秒)")
    args = parser.parse_args()

    params = {
        "codes": args.codes,
        "indicators": args.indicators,
        "starttime": args.start,
        "endtime": args.end,
    }

    try:
        client = IFindClient(timeout=args.timeout)
        body = client.post("snap_shot", params)
        print(json.dumps(make_output(body), ensure_ascii=False, indent=2))
    except IFindError as e:
        print(json.dumps(make_error(e.errorcode, e.errmsg), ensure_ascii=False, indent=2))
        sys.exit(1)

if __name__ == "__main__":
    main()
