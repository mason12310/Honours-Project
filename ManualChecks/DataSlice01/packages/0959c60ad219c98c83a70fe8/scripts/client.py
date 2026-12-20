"""iFinD HTTP API client — zero external dependencies.

Uses only urllib.request, json, os, time, tempfile from stdlib.
Token cached to temp file; QPS throttled at 10 req/s.
CRITICAL: Only uses /get_access_token (idempotent). Never /update_access_token.
"""
import json
import os
import sys
import tempfile
import time
import urllib.request
import urllib.error
from datetime import datetime, timedelta

BASE_URL = "https://quantapi.51ifind.com/api/v1"
TOKEN_CACHE = os.path.join(tempfile.gettempdir(), "ifind_token.json")
TOKEN_MAX_AGE_DAYS = 6  # refresh proactively (token expires at 7 days)
MIN_INTERVAL = 0.1  # 10 QPS
DEFAULT_TIMEOUT = 30
_TOKEN_EXPIRED_CODES = frozenset({-1010, -1300, -1301, -1302})


class IFindError(Exception):
    def __init__(self, errorcode, errmsg):
        self.errorcode = errorcode
        self.errmsg = errmsg
        super().__init__(f"iFind error {errorcode}: {errmsg}")


class IFindClient:
    def __init__(self, refresh_token=None, timeout=None):
        self.refresh_token = refresh_token or os.environ.get("IFIND_REFRESH_TOKEN", "")
        if not self.refresh_token:
            print("ERROR: IFIND_REFRESH_TOKEN not set", file=sys.stderr)
            sys.exit(1)
        self.timeout = timeout or int(os.environ.get("IFIND_HTTP_TIMEOUT", DEFAULT_TIMEOUT))
        self._access_token = None
        self._last_request_time = 0.0

    # ── Token management ──

    def _load_cached_token(self):
        try:
            with open(TOKEN_CACHE, "r") as f:
                cache = json.load(f)
            obtained = datetime.fromisoformat(cache["obtained_at"])
            if datetime.now() - obtained < timedelta(days=TOKEN_MAX_AGE_DAYS):
                return cache["access_token"]
        except (FileNotFoundError, KeyError, ValueError, json.JSONDecodeError):
            pass
        return None

    def _save_cached_token(self, token):
        cache = {"access_token": token, "obtained_at": datetime.now().isoformat()}
        try:
            with open(TOKEN_CACHE, "w") as f:
                json.dump(cache, f)
        except OSError:
            pass  # non-critical

    def _clear_cached_token(self):
        try:
            os.remove(TOKEN_CACHE)
        except OSError:
            pass

    def get_access_token(self, force_refresh=False):
        if not force_refresh and self._access_token:
            return self._access_token
        if not force_refresh:
            cached = self._load_cached_token()
            if cached:
                self._access_token = cached
                return cached
        # Fetch from server — always /get_access_token (idempotent)
        headers = {
            "Content-Type": "application/json",
            "refresh_token": self.refresh_token,
        }
        req = urllib.request.Request(
            f"{BASE_URL}/get_access_token", headers=headers, method="POST"
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                body = json.loads(resp.read().decode("utf-8"))
        except (urllib.error.URLError, OSError) as e:
            raise IFindError(-1001, f"connection error: {e}")
        if body.get("errorcode", 0) != 0:
            raise IFindError(body.get("errorcode", -1), body.get("errmsg", "auth failed"))
        token = body.get("data", {}).get("access_token")
        if not token:
            raise IFindError(-1, "missing access_token in response")
        self._access_token = token
        self._save_cached_token(token)
        return token

    # ── HTTP plumbing ──

    def _throttle(self):
        now = time.time()
        elapsed = now - self._last_request_time
        if elapsed < MIN_INTERVAL:
            time.sleep(MIN_INTERVAL - elapsed)
        self._last_request_time = time.time()

    def post(self, endpoint, params):
        """POST to iFind API endpoint. Returns full response dict.

        On token-expired errors, refreshes token and retries once.
        """
        return self._call_with_retry(endpoint, params)

    def _do_post(self, endpoint, params):
        self._throttle()
        token = self.get_access_token()
        url = f"{BASE_URL}/{endpoint}"
        headers = {
            "Content-Type": "application/json",
            "access_token": token,
        }
        data = json.dumps(params).encode("utf-8")
        req = urllib.request.Request(url, data=data, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                body = json.loads(resp.read().decode("utf-8"))
        except (urllib.error.URLError, OSError) as e:
            raise IFindError(-1001, f"connection error: {e}")
        errorcode = body.get("errorcode", 0)
        if errorcode != 0:
            raise IFindError(errorcode, body.get("errmsg", ""))
        return body

    def _call_with_retry(self, endpoint, params):
        try:
            return self._do_post(endpoint, params)
        except IFindError as e:
            if e.errorcode not in _TOKEN_EXPIRED_CODES:
                raise
            print(f"[iFind] Token expired ({e.errorcode}), refreshing...", file=sys.stderr)
            self._clear_cached_token()
            self._access_token = None
            self.get_access_token(force_refresh=True)
            return self._do_post(endpoint, params)


def make_output(body, success=True):
    """Standardize script output from iFind response body."""
    return {
        "success": success,
        "data": body.get("tables"),
        "dataVol": body.get("dataVol"),
        "perf": body.get("perf"),
        "errorcode": body.get("errorcode", 0),
        "errmsg": body.get("errmsg", "success"),
    }


def make_error(errorcode, errmsg):
    return {
        "success": False,
        "data": None,
        "dataVol": None,
        "perf": None,
        "errorcode": errorcode,
        "errmsg": errmsg,
    }


def run_script(endpoint, params, timeout=None):
    """Common entry point for simple scripts: create client, call, print JSON."""
    try:
        client = IFindClient(timeout=timeout)
        body = client.post(endpoint, params)
        print(json.dumps(make_output(body), ensure_ascii=False, indent=2))
    except IFindError as e:
        print(json.dumps(make_error(e.errorcode, e.errmsg), ensure_ascii=False, indent=2))
        sys.exit(1)
