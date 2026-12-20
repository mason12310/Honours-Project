#!/usr/bin/env python3
"""iFind 基础数据 — 财务/基本面指标快照 (indipara 格式)

指标数以万计，无法全部列举。如需查询特定指标，请先在 iFind 超级命令终端中搜索
指标英文名和参数，然后将结果传入 --indipara 参数。
"""
import sys, os, json, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from client import IFindClient, IFindError, make_output, make_error

def main():
    parser = argparse.ArgumentParser(
        description="iFind 基础数据 (indipara 格式)",
        epilog='示例: python basic_data.py --codes "300033.SZ" --indipara \'[{"indicator":"ths_roe_stock","indiparams":["20241231"]}]\''
    )
    parser.add_argument("--codes", required=True, help="证券代码，逗号分隔")
    parser.add_argument("--indipara", required=True, help="指标参数 JSON 数组")
    parser.add_argument("--timeout", type=int, help="请求超时(秒)")
    args = parser.parse_args()

    params = {
        "codes": args.codes,
        "indipara": json.loads(args.indipara),
    }

    try:
        client = IFindClient(timeout=args.timeout)
        body = client.post("basic_data_service", params)
        print(json.dumps(make_output(body), ensure_ascii=False, indent=2))
    except IFindError as e:
        print(json.dumps(make_error(e.errorcode, e.errmsg), ensure_ascii=False, indent=2))
        sys.exit(1)

if __name__ == "__main__":
    main()
