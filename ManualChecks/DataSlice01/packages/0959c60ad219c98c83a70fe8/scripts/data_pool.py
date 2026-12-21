#!/usr/bin/env python3
"""iFind 专题报表 — 各类主题报表数据查询"""
import sys, os, json, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from client import IFindClient, IFindError, make_output, make_error

def main():
    parser = argparse.ArgumentParser(description="iFind 专题报表")
    parser.add_argument("--reportname", required=True, help="报表编码 (如 p03341)")
    parser.add_argument("--functionpara", required=True, help="参数 JSON (如 '{\"sdate\":\"20210421\"}')")
    parser.add_argument("--outputpara", required=True, help="输出字段 (如 p03341_f001:Y,p03341_f002:Y)")
    parser.add_argument("--timeout", type=int, help="请求超时(秒)")
    args = parser.parse_args()

    params = {
        "reportname": args.reportname,
        "functionpara": json.loads(args.functionpara),
        "outputpara": args.outputpara,
    }

    try:
        client = IFindClient(timeout=args.timeout)
        body = client.post("data_pool", params)
        print(json.dumps(make_output(body), ensure_ascii=False, indent=2))
    except IFindError as e:
        print(json.dumps(make_error(e.errorcode, e.errmsg), ensure_ascii=False, indent=2))
        sys.exit(1)

if __name__ == "__main__":
    main()
