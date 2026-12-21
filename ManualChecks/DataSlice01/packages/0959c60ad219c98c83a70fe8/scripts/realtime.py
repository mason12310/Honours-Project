#!/usr/bin/env python3
"""iFind 实时行情 — 获取最新价、盘口、资金流等"""
import sys, os, json, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from client import IFindClient, IFindError, make_output, make_error

def main():
    parser = argparse.ArgumentParser(description="iFind 实时行情")
    parser.add_argument("--codes", required=True, help="证券代码，逗号分隔 (如 300033.SZ,600030.SH)")
    parser.add_argument("--indicators", required=True, help="指标，逗号分隔 (如 latest,changeRatio,volume)")
    parser.add_argument("--pricetype", help="报价类型: 1-全价 2-净价 (仅债券)")
    parser.add_argument("--timeout", type=int, help="请求超时(秒)")
    args = parser.parse_args()

    params = {"codes": args.codes, "indicators": args.indicators}
    if args.pricetype:
        params["functionpara"] = {"pricetype": args.pricetype}

    try:
        client = IFindClient(timeout=args.timeout)
        body = client.post("real_time_quotation", params)
        print(json.dumps(make_output(body), ensure_ascii=False, indent=2))
    except IFindError as e:
        print(json.dumps(make_error(e.errorcode, e.errmsg), ensure_ascii=False, indent=2))
        sys.exit(1)

if __name__ == "__main__":
    main()
