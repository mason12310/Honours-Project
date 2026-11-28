"""
Kalshi Scout Agent (Public API Version)
Fetches top markets and trades from Kalshi's public API.
No authentication required.
"""
import json
import requests
import time
import logging
from typing import List, Dict, Any
from pathlib import Path

# Setup logging
Path("logs").mkdir(exist_ok=True)
logger = logging.getLogger("kalshi_scout")
if not logger.handlers:
    logger.setLevel(logging.INFO)
    fh = logging.FileHandler("logs/kalshi_scout.log")
    ch = logging.StreamHandler()
    formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    fh.setFormatter(formatter)
    ch.setFormatter(formatter)
    logger.addHandler(fh)
    logger.addHandler(ch)

class KalshiScout:
    def __init__(self):
        self.api_base = "https://api.elections.kalshi.com/trade-api/v2"
        self.data_dir = Path("data")
        self.data_dir.mkdir(exist_ok=True)
    
    def _request_with_retry(self, url: str, params: Dict = None) -> Any:
        retries = 3
        backoff = 1
        for attempt in range(retries):
            try:
                response = requests.get(url, params=params, timeout=10)
                # Don't retry on 404 - resource simply doesn't exist
                if response.status_code == 404:
                    logger.warning(f"404 Not Found (skipping, no retry): {url}")
                    return None
                response.raise_for_status()
                return response.json()
            except requests.exceptions.RequestException as e:
                logger.warning(f"Request failed (Attempt {attempt+1}/{retries}): {e}")
                if attempt == retries - 1:
                    logger.error(f"All retries failed for {url}")
                    return None
                time.sleep(backoff)
                backoff *= 2
        return None

    def get_markets(self, limit: int = 100) -> List[Dict]:
        """Fetch active markets from Kalshi"""
        url = f"{self.api_base}/markets"
        params = {"status": "open", "limit": limit}
        
        data = self._request_with_retry(url, params)
        if not data:
            return []
        return data.get("markets", [])
    
    def get_market_details(self, ticker: str) -> Dict:
        """Fetch market details"""
        url = f"{self.api_base}/markets/{ticker}"
        data = self._request_with_retry(url)
        return data.get("market", {}) if data else {}

    def get_market_trades(self, ticker: str, limit: int = 100) -> List[Dict]:
        """Fetch trades for a given market"""
        url = f"{self.api_base}/markets/{ticker}/trades"
        params = {"limit": limit}
        data = self._request_with_retry(url, params)
        return data.get("trades", []) if data else []

    def get_orderbook(self, ticker: str) -> Dict:
        """Fetch orderbook as fallback for market activity data"""
        url = f"{self.api_base}/markets/{ticker}/orderbook"
        data = self._request_with_retry(url)
        return data.get("orderbook", {}) if data else {}

    def get_top_markets(self, markets: List[Dict], limit: int = 20) -> List[Dict]:
        """Identify top markets by volume / activity"""
        # Sort by volume
        markets_sorted = sorted(markets, key=lambda x: x.get('volume', 0), reverse=True)
        return markets_sorted[:limit]

    def run(self) -> Dict[str, Any]:
        logger.info("Fetching Kalshi markets (Public API)...")
        markets = self.get_markets()
        
        if not markets:
            logger.warning("No markets found.")
            return {}
            
        logger.info(f"Found {len(markets)} open markets. Selecting top 20 by volume...")
        
        top_markets = self.get_top_markets(markets, 20)
        
        market_results = {}
        
        for i, market in enumerate(top_markets):
            ticker = market.get('ticker')
            if not ticker:
                continue
                
            logger.info(f"Processing {ticker} ({i+1}/{len(top_markets)})")
            details = self.get_market_details(ticker)
            trades = self.get_market_trades(ticker)
            
            trade_count = len(trades)
            price_history = [t.get("price") for t in trades[:10] if "price" in t]
            
            # Fallback: if no trades, try orderbook for activity signal
            if trade_count == 0:
                orderbook = self.get_orderbook(ticker)
                yes_bids = orderbook.get("yes", [])
                no_bids  = orderbook.get("no", [])
                trade_count = len(yes_bids) + len(no_bids)  # proxy: depth of book
                if yes_bids:
                    price_history = [b.get("price") for b in yes_bids[:5] if "price" in b]
            
            market_results[ticker] = {
                "title":         details.get("title") or market.get("title", "Unknown"),
                "category":      details.get("event_category") or details.get("category", "Unknown"),
                "volume":        details.get("volume") or market.get("volume", 0),
                "trade_count":   trade_count,
                "price_history": price_history
            }
            time.sleep(0.3)
            
        markets_file = self.data_dir / "kalshi_markets.json"
        with open(markets_file, "w") as f:
            json.dump(market_results, f, indent=2)
        logger.info(f"Saved {len(market_results)} markets to {markets_file}")
            
        wallets_file = self.data_dir / "kalshi_wallets.json"
        with open(wallets_file, "w") as f:
            json.dump({"__note__": "Public API limitation: no user identifiers in public data."}, f, indent=2)
        logger.info(f"Saved empty/stubbed wallet file to {wallets_file}")

        return market_results

if __name__ == "__main__":
    scout = KalshiScout()
    scout.run()