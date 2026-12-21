#!/usr/bin/env python3
"""iFind 智能选股 — 关键词搜索选股

注：完整条件筛选需通过 iFind 超级命令终端构建条件 JSON，本脚本封装关键词搜索接口。
"""
import sys, os, json, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from client import IFindClient, IFindError, make_output, make_error

def main():
    parser = argparse.ArgumentParser(description="iFind 智能选股")
    parser.add_argument("--keyword", required=True, help="搜索关键词 (如 '个股热度')")
    parser.add_argument("--type", required=True, dest="search_type", help="搜索类别 (如 stock)")
    parser.add_argument("--timeout", type=int, help="请求超时(秒)")
    args = parser.parse_args()

    params = {
        "searchstring": args.keyword,
        "searchtype": args.search_type,
    }

    try:
        client = IFindClient(timeout=args.timeout)
        body = client.post("smart_stock_picking", params)
        print(json.dumps(make_output(body), ensure_ascii=False, indent=2))
    except IFindError as e:
        print(json.dumps(make_error(e.errorcode, e.errmsg), ensure_ascii=False, indent=2))
        sys.exit(1)

if __name__ == "__main__":
    main()
