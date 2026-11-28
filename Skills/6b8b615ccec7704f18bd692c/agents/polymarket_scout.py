"""
Polymarket Scout Agent
Discovers top consistent traders using the Polymarket Data API (no auth required).

Strategy:
  1. Pull active events from gamma-api.polymarket.com to gather seed wallet addresses
     (submitted_by, marketMakerAddress fields embedded in market metadata)
  2. For each unique address, fetch their full position history from:
         https://data-api.polymarket.com/positions?user={address}
  3. Aggregate real stats: trade counts, volume, markets traded, PnL-based win rate
  4. Score and save to data/polymarket_wallets.json
"""
import json
import requests
import time
import logging
from typing import List, Dict, Any, Optional, Set
from pathlib import Path
from dotenv import load_dotenv

# Setup logging
Path("logs").mkdir(exist_ok=True)
logger = logging.getLogger("polymarket_scout")
if not logger.handlers:
    logger.setLevel(logging.INFO)
    fh = logging.FileHandler("logs/polymarket_scout.log")
    ch = logging.StreamHandler()
    formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    fh.setFormatter(formatter)
    ch.setFormatter(formatter)
    logger.addHandler(fh)
    logger.addHandler(ch)

load_dotenv()

GAMMA_API   = "https://gamma-api.polymarket.com"
DATA_API    = "https://data-api.polymarket.com"


class PolymarketScout:
    def __init__(self):
        self.data_dir = Path("data")
        self.data_dir.mkdir(exist_ok=True)

    # ------------------------------------------------------------------ #
    #  HTTP helpers                                                        #
    # ------------------------------------------------------------------ #

    def _get(self, url: str, params: Dict = None) -> Optional[Any]:
        """GET with 3-attempt exponential backoff. Returns None on any failure."""
        backoff = 1
        for attempt in range(3):
            try:
                r = requests.get(url, params=params, timeout=12)
                if r.status_code == 401:
                    logger.warning(f"401 Unauthorized — skipping {url}")
                    return None
                if r.status_code == 404:
                    logger.warning(f"404 Not Found — skipping {url}")
                    return None
                r.raise_for_status()
                return r.json()
            except requests.exceptions.RequestException as e:
                logger.warning(f"Request failed (attempt {attempt+1}/3): {e}")
                if attempt == 2:
                    logger.error(f"All retries exhausted for {url}")
                    return None
                time.sleep(backoff)
                backoff *= 2
        return None

    # ------------------------------------------------------------------ #
    #  Step 1 — discover wallet addresses from event metadata             #
    # ------------------------------------------------------------------ #

    def discover_wallets_from_events(self, limit: int = 100) -> Set[str]:
        """
        Pull active events from Gamma API and harvest any Ethereum-style
        0x... addresses embedded in the metadata (submitted_by, marketMakerAddress,
        resolvedBy, etc.).
        """
        logger.info(f"Discovering wallet addresses from up to {limit} Gamma API events...")
        data = self._get(f"{GAMMA_API}/events", {"limit": limit, "active": "true"})
        if not data:
            logger.warning("No events returned from Gamma API.")
            return set()

        wallets: Set[str] = set()
        for event in data:
            for market in event.get("markets", []):
                for field in ["submitted_by", "marketMakerAddress", "resolvedBy"]:
                    val = market.get(field, "")
                    if isinstance(val, str) and val.startswith("0x") and len(val) == 42:
                        wallets.add(val.lower())
            # top-level event may also have creator-type fields
            for field in ["createdBy", "submitted_by"]:
                val = event.get(field, "")
                if isinstance(val, str) and val.startswith("0x") and len(val) == 42:
                    wallets.add(val.lower())

        logger.info(f"Discovered {len(wallets)} unique wallet addresses.")
        return wallets

    # ------------------------------------------------------------------ #
    #  Step 2 — fetch positions for a given wallet                        #
    # ------------------------------------------------------------------ #

    def fetch_wallet_positions(self, address: str) -> List[Dict]:
        """
        Fetch position history for a single wallet from the Data API.
        Returns list of position objects (each has title, size, cashPnl, etc.).
        """
        data = self._get(f"{DATA_API}/positions", {"user": address, "limit": 500})
        if data is None:
            return []
        if isinstance(data, list):
            return data
        # Some responses wrap in a dict
        return data.get("data", []) if isinstance(data, dict) else []

    def fetch_wallet_activity(self, address: str) -> List[Dict]:
        """
        Fetch raw trade activity for a wallet. Falls back gracefully to [].
        """
        data = self._get(f"{DATA_API}/activity", {"user": address, "limit": 500})
        if not data or not isinstance(data, list):
            return []
        return data

    # ------------------------------------------------------------------ #
    #  Step 3 — build wallet stats from positions                         #
    # ------------------------------------------------------------------ #

    def build_wallet_stats(self, address: str, positions: List[Dict]) -> Optional[Dict]:
        """
        Condense a wallet's positions into summary statistics.
        Each element in positions = 1 market position (one trade/bet).
        Returns None if the wallet has 0 positions.
        """
        if not positions:
            return None

        markets_traded    = []
        total_volume      = 0.0
        winning_positions = 0

        for pos in positions:
            # Real field names confirmed from API:
            # title, size (token count), avgPrice, cashPnl, realizedPnl, totalBought
            title     = pos.get("title") or pos.get("slug") or "Unknown Market"
            markets_traded.append(title)

            # Volume = totalBought (USD spent) is the most accurate volume metric
            total_bought = float(pos.get("totalBought", 0) or 0)
            if total_bought == 0:
                # fallback: size * avgPrice
                size      = float(pos.get("size", 0) or 0)
                avg_price = float(pos.get("avgPrice", 0.5) or 0.5)
                total_bought = size * avg_price
            total_volume += total_bought

            # Win = positive cashPnl (settled) OR positive realizedPnl
            cash_pnl     = float(pos.get("cashPnl", 0) or 0)
            realized_pnl = float(pos.get("realizedPnl", 0) or 0)
            if cash_pnl > 0 or realized_pnl > 0:
                winning_positions += 1

        trade_count = len(positions)
        win_rate    = winning_positions / trade_count if trade_count else 0.5

        return {
            "trade_count":    trade_count,
            "total_volume":   round(total_volume, 4),
            "markets_traded": list(set(markets_traded)),
            "win_rate":       round(win_rate, 4),
        }

    # ------------------------------------------------------------------ #
    #  Step 4 — score and filter                                          #
    # ------------------------------------------------------------------ #

    def score_wallets(self, raw_wallets: Dict[str, Dict]) -> Dict[str, Dict]:
        """
        Apply the consistency score formula.
        Filter threshold is >= 1 position so any real wallet data passes through.
        """
        # Keep all wallets with at least 1 position
        filtered = {k: v for k, v in raw_wallets.items() if v["trade_count"] >= 1}

        if not filtered:
            logger.warning("No wallet data found at all — saving empty output.")
            return {}

        max_trades = max(v["trade_count"]  for v in filtered.values()) or 1
        max_vol    = max(v["total_volume"] for v in filtered.values()) or 1

        for addr, stats in filtered.items():
            tc_norm = stats["trade_count"]  / max_trades
            vl_norm = stats["total_volume"] / max_vol
            stats["consistency_score"] = round(
                (stats["win_rate"] * 0.4) + (tc_norm * 0.3) + (vl_norm * 0.3), 4
            )

        # Sort by score descending
        return dict(sorted(filtered.items(),
                            key=lambda item: item[1]["consistency_score"],
                            reverse=True))

    # ------------------------------------------------------------------ #
    #  Main run                                                           #
    # ------------------------------------------------------------------ #

    def run(self) -> Dict[str, Any]:
        logger.info("=== Polymarket Scout starting (Data API, no auth required) ===")

        # 1. Discover seed wallets from event metadata
        seed_wallets = self.discover_wallets_from_events(limit=100)
        if not seed_wallets:
            logger.error("Could not discover any wallet addresses. Saving empty output.")
            self._save({})
            return {}

        # 2. Fetch positions for each wallet
        raw_wallets: Dict[str, Dict] = {}
        total = len(seed_wallets)
        for i, address in enumerate(seed_wallets, 1):
            logger.info(f"Fetching positions for wallet {i}/{total}: {address}")
            positions = self.fetch_wallet_positions(address)

            if not positions:
                # Try activity endpoint as a fallback
                activity = self.fetch_wallet_activity(address)
                if activity:
                    # Wrap activity records into position-like dicts
                    positions = [{"title": a.get("title", "Unknown"), "size": a.get("size", 0),
                                  "avgPrice": a.get("price", 0.5), "cashPnl": 0} for a in activity]

            stats = self.build_wallet_stats(address, positions)
            if stats:
                raw_wallets[address] = stats

            time.sleep(0.15)  # be polite

        logger.info(f"Built stats for {len(raw_wallets)} wallets out of {total} discovered.")

        # 3. Score
        scored = self.score_wallets(raw_wallets)
        logger.info(f"Final scored wallet count: {len(scored)}")

        # 4. Save
        self._save(scored)
        return scored

    def _save(self, data: Dict) -> None:
        out = self.data_dir / "polymarket_wallets.json"
        with open(out, "w") as f:
            json.dump(data, f, indent=2)
        logger.info(f"Saved {len(data)} wallets → {out}")


if __name__ == "__main__":
    scout = PolymarketScout()
    scout.run()