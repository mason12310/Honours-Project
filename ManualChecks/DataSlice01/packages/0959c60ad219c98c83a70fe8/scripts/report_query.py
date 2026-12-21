#!/usr/bin/env python3
"""iFind 公告查询 — 上市公司公告检索"""
import sys, os, json, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from client import IFindClient, IFindError, make_output, make_error

def main():
    parser = argparse.ArgumentParser(description="iFind 公告查询")
    parser.add_argument("--codes", default="", help="证券代码，逗号分隔 (可为空配合 --mode)")
    parser.add_argument("--outputpara", required=True, help="输出字段 (如 reportDate:Y,thscode:Y)")
    parser.add_argument("--report-type", help="公告类型 (如 901)")
    parser.add_argument("--begin-date", help="公告开始日期 (YYYY-MM-DD)")
    parser.add_argument("--end-date", help="公告截止日期 (YYYY-MM-DD)")
    parser.add_argument("--begin-ctime", help="发布开始时间 (YYYY-MM-DD HH:mm:ss)")
    parser.add_argument("--end-ctime", help="发布截止时间 (YYYY-MM-DD HH:mm:ss)")
    parser.add_argument("--keyword", help="标题关键词")
    parser.add_argument("--mode", help="板块模式: allAStock/allBond 等")
    parser.add_argument("--begin-seq", help="开始 seq")
    parser.add_argument("--end-seq", help="截止 seq")
    parser.add_argument("--timeout", type=int, help="请求超时(秒)")
    args = parser.parse_args()

    params = {"codes": args.codes, "outputpara": args.outputpara}
    fp = {}
    if args.report_type:
        fp["reportType"] = args.report_type
    if args.keyword:
        fp["keyWord"] = args.keyword
    if args.mode:
        fp["mode"] = args.mode
    if fp:
        params["functionpara"] = fp
    if args.begin_date:
        params["beginrDate"] = args.begin_date
    if args.end_date:
        params["endrDate"] = args.end_date
    if args.begin_ctime:
        params["begincTime"] = args.begin_ctime
    if args.end_ctime:
        params["endcTime"] = args.end_ctime
    if args.begin_seq:
        params["beginSeq"] = args.begin_seq
    if args.end_seq:
        params["endSeq"] = args.end_seq

    try:
        client = IFindClient(timeout=args.timeout)
        body = client.post("report_query", params)
        print(json.dumps(make_output(body), ensure_ascii=False, indent=2))
    except IFindError as e:
        print(json.dumps(make_error(e.errorcode, e.errmsg), ensure_ascii=False, indent=2))
        sys.exit(1)

if __name__ == "__main__":
    main()
