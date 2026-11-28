"""
Main orchestrator for the prediction market copy-trading research tool
Runs all agents in sequence: scouts -> mapper -> enrichment -> chat interface
"""
import os
import sys
import argparse
import logging
from datetime import datetime
from pathlib import Path

# Setup logging
Path("logs").mkdir(exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("logs/main.log"),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger("main")

# Add agents directory to path
sys.path.append(str(Path(__file__).parent / "agents"))

from agents.polymarket_scout import PolymarketScout
from agents.kalshi_scout import KalshiScout
from agents.niche_mapper import NicheMapper
from agents.enrichment import EnrichmentAgent
from agents.chat_agent import ChatAgent
from agents.learning_loop import LearningLoop

def main():
    parser = argparse.ArgumentParser(description="Prediction Market Copy-Trading Research Tool")
    parser.add_argument("--skip-scraping", action="store_true", help="Load existing data, go straight to chat")
    parser.add_argument("--skip-enrichment", action="store_true", help="Skip Apify enrichment step")
    args = parser.parse_args()

    logger.info("=" * 60)
    logger.info("Prediction Market Copy-Trading Research Tool Started")
    logger.info("=" * 60)

    if not args.skip_scraping:
        # Step 1: Run Polymarket Scout
        try:
            logger.info("Step 1/5: Running Polymarket Scout...")
            polymarket_scout = PolymarketScout()
            polymarket_scout.run()
        except Exception as e:
            logger.error(f"Polymarket Scout failed: {e}")

        # Step 2: Run Kalshi Scout
        try:
            logger.info("Step 2/5: Running Kalshi Scout...")
            kalshi_scout = KalshiScout()
            kalshi_scout.run()
        except Exception as e:
            logger.error(f"Kalshi Scout failed: {e}")

        # Step 3: Run Niche Mapper
        try:
            logger.info("Step 3/5: Running Niche Mapper...")
            niche_mapper = NicheMapper()
            niche_mapper.run()
        except Exception as e:
            logger.error(f"Niche Mapper failed: {e}")

        # Step 4: Run Enrichment Agent
        if not args.skip_enrichment:
            try:
                logger.info("Step 4/5: Running Enrichment Agent...")
                enrichment_agent = EnrichmentAgent()
                enrichment_agent.run()
            except Exception as e:
                logger.error(f"Enrichment Agent failed: {e}")
        else:
            logger.info("Step 4/5: Skipping Enrichment Agent as requested.")
    else:
        logger.info("Skipping data gathering steps as requested.")

    # Step 4.5: Learning Loop — compare this run against the previous one
    try:
        logger.info("Step 4.5: Running Learning Loop (delta analysis)...")
        learning_loop = LearningLoop()
        learning_loop.run()
    except Exception as e:
        logger.error(f"Learning Loop failed: {e}")

    # Step 5: Start Chat Interface
    try:
        logger.info("Step 5/5: Starting Chat Interface...")
        logger.info("Data pipeline complete! Launching interactive chat.")
        chat_agent = ChatAgent()
        chat_agent.chat()
    except Exception as e:
        logger.error(f"Chat Interface failed: {e}")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        logger.info("Pipeline interrupted by user. Exiting...")
    except Exception as e:
        logger.error(f"Critical error in pipeline: {e}")
        sys.exit(1)