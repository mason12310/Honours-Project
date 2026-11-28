"""
Niche Mapper Agent
Categorizes wallets by topic based on market data
"""
import json
import logging
from typing import Dict, Any
from pathlib import Path

# Setup logging
Path("logs").mkdir(exist_ok=True)
logger = logging.getLogger("niche_mapper")
if not logger.handlers:
    logger.setLevel(logging.INFO)
    fh = logging.FileHandler("logs/niche_mapper.log")
    ch = logging.StreamHandler()
    formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    fh.setFormatter(formatter)
    ch.setFormatter(formatter)
    logger.addHandler(fh)
    logger.addHandler(ch)

class NicheMapper:
    def __init__(self):
        self.data_dir = Path("data")
        
        # Exact categories defined by spec
        self.categories = {
            'NBA/Sports': ['nba', 'nfl', 'mlb', 'nhl', 'basketball', 'football', 'soccer', 'sports', 'championship', 'playoff', 'superbowl', 'world cup', 'match', 'game', 'team', 'player', 'mvp'],
            'Politics': ['election', 'president', 'senate', 'congress', 'vote', 'democrat', 'republican', 'trump', 'biden', 'harris', 'governor', 'poll', 'approval', 'legislation', 'bill', 'policy'],
            'Crypto': ['bitcoin', 'ethereum', 'btc', 'eth', 'crypto', 'token', 'defi', 'blockchain', 'sol', 'bnb', 'coinbase', 'binance'],
            'Weather': ['weather', 'temperature', 'hurricane', 'storm', 'rain', 'snow', 'climate', 'forecast'],
            'Economics': ['fed', 'inflation', 'gdp', 'recession', 'interest rate', 'unemployment', 'market', 'stocks', 'sp500', 'nasdaq']
        }
    
    def _score_markets(self, markets: list) -> Dict[str, float]:
        """Score a list of market titles against categories and return percentages"""
        scores = {cat: 0 for cat in self.categories.keys()}
        total_matches = 0
        
        for market in markets:
            market_lower = str(market).lower()
            for cat, keywords in self.categories.items():
                if any(kw in market_lower for kw in keywords):
                    scores[cat] += 1
                    total_matches += 1
                    
        # Convert to percentages
        if total_matches > 0:
            for cat in scores:
                scores[cat] = scores[cat] / total_matches
                
        return scores

    def run(self) -> Dict[str, Any]:
        logger.info("Starting Niche Mapper...")
        
        # Load Polymarket wallets
        pm_path = self.data_dir / "polymarket_wallets.json"
        pm_data = {}
        if pm_path.exists():
            with open(pm_path, "r") as f:
                pm_data = json.load(f)
        else:
            logger.warning(f"{pm_path} not found.")
                
        categorized_wallets = {cat: {} for cat in self.categories.keys()}
        categorized_wallets["Uncategorized"] = {}
        
        for address, data in pm_data.items():
            markets_traded = data.get("markets_traded", [])
            scores = self._score_markets(markets_traded)
            
            # Find primary and secondary
            sorted_scores = sorted(scores.items(), key=lambda x: x[1], reverse=True)
            primary_cat, primary_score = sorted_scores[0]
            
            if primary_score == 0:
                # No matches
                categorized_wallets["Uncategorized"][address] = {
                    "source": "polymarket",
                    "stats": data
                }
                continue
                
            secondary_cat, secondary_score = None, 0
            if len(sorted_scores) > 1 and sorted_scores[1][1] > 0.3:
                secondary_cat, secondary_score = sorted_scores[1]
                
            categorized_wallets[primary_cat][address] = {
                "source": "polymarket",
                "primary_category": primary_cat,
                "secondary_category": secondary_cat,
                "category_confidence": primary_score,
                "stats": data
            }
            
        # Write Out
        out_path = self.data_dir / "categorized_wallets.json"
        with open(out_path, "w") as f:
            json.dump(categorized_wallets, f, indent=2)
            
        logger.info("Category Distribution:")
        for cat, wallets in categorized_wallets.items():
            logger.info(f"  {cat}: {len(wallets)} wallets")
            
        return categorized_wallets

if __name__ == "__main__":
    mapper = NicheMapper()
    mapper.run()