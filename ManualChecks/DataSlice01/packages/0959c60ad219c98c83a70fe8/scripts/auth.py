#!/usr/bin/env python3
"""iFind 认证管理 — 获取/刷新 access_token"""
import sys, os, json, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from client import IFindClient, TOKEN_CACHE

def main():
    parser = argparse.ArgumentParser(description="iFind 认证管理")
    parser.add_argument("--refresh", action="store_true", help="清除本地缓存并重新获取 token")
    parser.add_argument("--timeout", type=int, help="请求超时(秒)")
    args = parser.parse_args()

    client = IFindClient(timeout=args.timeout)
    if args.refresh:
        client._clear_cached_token()
        client._access_token = None
    token = client.get_access_token(force_refresh=args.refresh)

    # Check cache status
    cache_exists = os.path.exists(TOKEN_CACHE)
    result = {
        "access_token": token,
        "token_cache_file": TOKEN_CACHE,
        "cache_exists": cache_exists,
        "refreshed": args.refresh,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
