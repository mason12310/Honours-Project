#!/usr/bin/env python3
"""iFind 错误信息查询 — 查询错误码含义"""
import sys, os, json, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from client import IFindClient, IFindError, make_output, make_error

def main():
    parser = argparse.ArgumentParser(description="iFind 错误信息查询")
    parser.add_argument("--code", type=int, required=True, help="错误码 (如 -1202)")
    parser.add_argument("--timeout", type=int, help="请求超时(秒)")
    args = parser.parse_args()

    try:
        client = IFindClient(timeout=args.timeout)
        body = client.post("get_error_message", {"errorcode": args.code})
        print(json.dumps(make_output(body), ensure_ascii=False, indent=2))
    except IFindError as e:
        print(json.dumps(make_error(e.errorcode, e.errmsg), ensure_ascii=False, indent=2))
        sys.exit(1)

if __name__ == "__main__":
    main()
