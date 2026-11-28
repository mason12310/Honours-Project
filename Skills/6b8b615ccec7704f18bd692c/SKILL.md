# CWT Prediction Market Research

## What this skill does
Runs the full prediction market copy-trading pipeline:
- Scouts profitable wallets on Polymarket and Kalshi
- Categorizes them by niche (sports/politics/crypto)
- Enriches with Apify context
- Provides chat interface for copy-trade recommendations

## How to run
Execute: python3 /Users/aditya4/Desktop/cwt-project/main.py
For chat only: python3 /Users/aditya4/Desktop/cwt-project/main.py --skip-scraping

## Learning loop
After each run, compare new wallet scores vs previous run.
If a wallet's consistency score improved, flag it as "rising".
If it dropped, flag it as "declining".
Save this delta to data/learning_log.json