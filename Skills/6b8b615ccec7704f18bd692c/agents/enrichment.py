"""
Enrichment Agent
Scrapes event context using Apify for deeper market analysis
"""
import json
import logging
import os
import re
from typing import Dict, Any
from pathlib import Path
from apify_client import ApifyClient
from datetime import datetime
from dotenv import load_dotenv

# Setup logging
Path("logs").mkdir(exist_ok=True)
logger = logging.getLogger("enrichment_agent")
if not logger.handlers:
    logger.setLevel(logging.INFO)
    fh = logging.FileHandler("logs/enrichment.log")
    ch = logging.StreamHandler()
    formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    fh.setFormatter(formatter)
    ch.setFormatter(formatter)
    logger.addHandler(fh)
    logger.addHandler(ch)

load_dotenv()

class EnrichmentAgent:
    def __init__(self):
        self.data_dir = Path("data")
        self.apify_token = os.getenv("APIFY_TOKEN")
        self.client = ApifyClient(self.apify_token) if self.apify_token else None
        
        if not self.client:
            logger.warning("Apify token not found. Enrichment will be bypassed.")

    def run(self) -> Dict[str, Any]:
        logger.info("Starting Enrichment Agent...")
        cat_file = self.data_dir / "categorized_wallets.json"
        
        if not cat_file.exists():
            logger.warning("categorized_wallets.json not found! Run Niche Mapper first.")
            return {}
            
        with open(cat_file, "r") as f:
            categorized = json.load(f)
            
        if not self.client:
            logger.warning("Skipping Apify enrichment due to missing token. (Graceful fallback)")
            # Just copy categorized to enriched so next step doesn't fail
            out_file = self.data_dir / "enriched_wallets.json"
            with open(out_file, "w") as f:
                json.dump(categorized, f, indent=2)
            return categorized
            
        enriched_data = {}
        timestamp = datetime.utcnow().isoformat() + "Z"
        
        for category, wallets in categorized.items():
            if category == "Uncategorized":
                continue
                
            logger.info(f"Enriching top 5 wallets for category: {category}")
            # Sort wallets by consistency_score
            sorted_wallets = sorted(
                wallets.items(), 
                key=lambda item: item[1].get("stats", {}).get("consistency_score", 0), 
                reverse=True
            )[:5]
            
            for address, w_data in sorted_wallets:
                logger.info(f"  Enriching wallet: {address}")
                markets = w_data.get("stats", {}).get("markets_traded", [])
                
                # Identify most traded markets
                top_markets = markets[:2]
                market_context = {}
                
                for market_title in top_markets:
                    logger.info(f"    Scraping context for: {market_title}")
                    try:
                        # Google Search — get top results for this market question
                        search_run = self.client.actor("apify/google-search-scraper").call(run_input={
                            "queries": market_title,
                            "maxPagesPerQuery": 1,
                            "resultsPerPage": 5
                        })
                        
                        search_results = []
                        for item in self.client.dataset(search_run["defaultDatasetId"]).iterate_items():
                            organic = item.get("organicResults", [])
                            search_results.extend([
                                {
                                    "title": r.get("title"),
                                    "url":   r.get("url"),
                                    "description": r.get("description")
                                }
                                for r in organic[:5]
                            ])
                        
                        market_context[market_title] = {
                            "search_results": search_results,
                            # Note: Polymarket is a React SPA — can't be scraped without a
                            # full Puppeteer headless browser session, so we rely on Google
                            # search results for market context instead.
                            "scraped_page": {"note": "Skipped — Polymarket requires JS rendering."}
                        }
                    except Exception as e:
                        logger.error(f"Failed to enrich market '{market_title}': {e}")
                        
                enriched_data[address] = {
                    "top_markets": top_markets,
                    "market_context": market_context,
                    "enrichment_timestamp": timestamp,
                    "original_data": w_data
                }
                
        out_file = self.data_dir / "enriched_wallets.json"
        with open(out_file, "w") as f:
            json.dump(enriched_data, f, indent=2)
            
        logger.info(f"Saved enriched data to {out_file}")
        return enriched_data

if __name__ == "__main__":
    agent = EnrichmentAgent()
    agent.run()