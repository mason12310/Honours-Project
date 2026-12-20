#!/usr/bin/env python3
"""iFind 代码转换 — 证券代码/简称转同花顺代码"""
import sys, os, json, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from client import IFindClient, IFindError, make_output, make_error

def main():
    parser = argparse.ArgumentParser(description="iFind 代码转换")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--seccode", help="证券代码 (如 000001)")
    group.add_argument("--secname", help="证券简称")
    parser.add_argument("--sectype", required=True, help="证券类型 (如 001)")
    parser.add_argument("--market", required=True, help="市场代码 (如 212001)")
    parser.add_argument("--tradestatus", required=True, help="交易状态: 0/1/2")
    parser.add_argument("--isexact", required=True, help="0=模糊 1=精确")
    parser.add_argument("--timeout", type=int, help="请求超时(秒)")
    args = parser.parse_args()

    params = {"functionpara": {}}
    if args.seccode:
        params["seccode"] = args.seccode
        params["functionpara"]["mode"] = "seccode"
    else:
        params["secname"] = args.secname
        params["functionpara"]["mode"] = "secname"
    params["functionpara"]["sectype"] = args.sectype
    params["functionpara"]["market"] = args.market
    params["functionpara"]["tradestatus"] = args.tradestatus
    params["functionpara"]["isexact"] = args.isexact

    try:
        client = IFindClient(timeout=args.timeout)
        body = client.post("get_thscode", params)
        print(json.dumps(make_output(body), ensure_ascii=False, indent=2))
    except IFindError as e:
        print(json.dumps(make_error(e.errorcode, e.errmsg), ensure_ascii=False, indent=2))
        sys.exit(1)

if __name__ == "__main__":
    main()
