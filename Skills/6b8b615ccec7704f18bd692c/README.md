# CrowdWisdomTrading 🎯
### Prediction Market Copy-Trading Research Tool

> An agentic Python backend that scouts consistent traders on Polymarket and Kalshi, categorizes them by niche expertise, enriches their profiles with real-world context, tracks performance across pipeline runs via a closed learning loop, and surfaces actionable copy-trade recommendations through an AI chat interface.

---

## Why This Exists

Prediction markets are one of the most efficient information-aggregation mechanisms ever built. Smart traders who repeatedly beat these markets — across politics, crypto, sports, and economics — are essentially crowdsourced analysts. This tool automates the process of **finding those traders**, ranking them by consistency, and generating AI-powered research to decide who is worth copy-trading.

---

## Architecture — 6-Agent Pipeline

```mermaid
graph TD
    classDef source fill:#FFD700,stroke:#B8860B,stroke-width:2px,color:#000;
    classDef agent fill:#87CEFA,stroke:#4682B4,stroke-width:2px,color:#000;
    classDef output fill:#98FB98,stroke:#2E8B57,stroke-width:2px,color:#000;
    classDef orchestrator fill:#FFB6C1,stroke:#C71585,stroke-width:2px,color:#000;
    classDef file fill:#E6E6FA,stroke:#8A2BE2,stroke-width:2px,color:#000;

    S[SKILL.md]:::file
    H{Hermes Agent<br/><i>orchestrator</i>}:::orchestrator

    P[Polymarket Gamma + Data API]:::source
    K[Kalshi REST API v2]:::source

    PS(polymarket_scout):::agent
    KS(kalshi_scout):::agent

    NM(niche_mapper<br/><i>keyword categorization</i>):::agent
    EN(enrichment<br/><i>Apify Google Search</i>):::agent
    LL(learning_loop<br/><i>delta analysis vs. last run</i>):::agent
    
    CA{chat_agent<br/><i>Gemini 2.5 Flash Q&A</i>}:::output

    S -.->|loads| H
    H --> P
    H --> K

    P --> PS
    K --> KS
    PS --> NM
    KS --> NM
    NM --> EN
    EN --> LL
    LL --> CA
```

### Agent Breakdown

| Agent | Input | Output | Key Logic |
|---|---|---|---|
| `polymarket_scout.py` | Gamma API events | `polymarket_wallets.json` | Discovers wallet addresses from market metadata, fetches position history via Data API, scores by win rate + trade count + volume |
| `kalshi_scout.py` | Kalshi REST v2 `/markets` | `kalshi_markets.json` | Fetches top 20 open markets by volume, skips 404 tickers gracefully, falls back to orderbook depth as activity signal |
| `niche_mapper.py` | `polymarket_wallets.json` | `categorized_wallets.json` | Keyword matching on market titles across 6 categories: NBA/Sports, Politics, Crypto, Weather, Economics, Uncategorized |
| `enrichment.py` | `categorized_wallets.json` | `enriched_wallets.json` | Apify google-search-scraper fetches top news articles and analysis for each wallet's most traded markets |
| `learning_loop.py` | Current + previous wallet snapshots | `learning_log.json` | Computes score_delta per wallet, classifies as rising/declining/new/gone, generates recommendation text, rotates snapshot for next run |
| `chat_agent.py` | All `data/*.json` files | Interactive CLI | Loads full pipeline context as Gemini system prompt, multi-turn chat for copy-trade research Q&A |

---

## Consistency Score Formula

Every Polymarket wallet is scored using a weighted composite:

```
consistency_score = (win_rate x 0.4) + (trade_count_norm x 0.3) + (volume_norm x 0.3)
```

Where `trade_count_norm` and `volume_norm` are min-max normalized across all wallets in that run.

- **win_rate** — fraction of positions that closed with positive `cashPnl` or `realizedPnl`
- **trade_count_norm** — relative trading frequency (how active vs. peers)
- **volume_norm** — relative USD exposure (`totalBought` from the Data API)

---

## Tech Stack

| Layer | Technology |
|---|---|
| Language | Python 3.11+ |
| LLM | Google Gemini 2.5 Flash (google-genai SDK) |
| Market Data | Polymarket Gamma API + Data API (zero auth required) |
| Market Data | Kalshi REST API v2 (public endpoints) |
| Web Enrichment | Apify google-search-scraper actor |
| Orchestration | main.py with argparse CLI flags |
| Logging | Per-agent rotating file handlers to logs/*.log |

---

## Hermes Agent Integration

This project is orchestrated via **Hermes Agent** (Nous Research) using `SKILL.md`. Hermes reads the skill definition, runs the full pipeline, reads the output data files, and answers copy-trade research questions directly in its chat interface — no separate setup needed beyond configuring the `.env`.

The closed learning loop pattern in `learning_loop.py` is directly inspired by Hermes's built-in skill improvement system — each pipeline run produces a structured delta report (`learning_log.json`) that makes the next copy-trade recommendation smarter and more grounded in trend data rather than a single snapshot.

**How to use with Hermes:**
1. Open Hermes Agent and load the `SKILL.md` from this repo
2. Hermes reads the skill and understands the pipeline structure
3. Run `python3 main.py` to populate the `data/` folder
4. Ask Hermes questions like *"Which wallets are rising this week?"* or *"Who should I copy trade in crypto?"* — it reads the JSON output files directly

---

## Quick Start

### 1. Clone and set up the environment

```bash
git clone <repo-url>
cd cwt-project
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
```

### 2. Configure API keys

Open `.env` and fill in your keys:

```env
GEMINI_API_KEY=your_google_gemini_key_here
APIFY_TOKEN=your_apify_token_here          # optional, enrichment step only
```

Where to get them:
- **Gemini API** — https://aistudio.google.com/app/apikey (free tier available)
- **Apify token** — https://console.apify.com/account/integrations (free plan works)

### 3. Run the full pipeline

```bash
python3 main.py
```

Runs all 6 agents sequentially then drops you into the AI chat interface.

### 4. Use cached data (skip scraping)

Once you have run the pipeline at least once:

```bash
# Re-run analysis and chat on existing data
python3 main.py --skip-scraping

# Skip both scraping and enrichment (fastest)
python3 main.py --skip-scraping --skip-enrichment
```

### 5. Run individual agents

Each agent is fully standalone:

```bash
python3 agents/polymarket_scout.py
python3 agents/kalshi_scout.py
python3 agents/niche_mapper.py
python3 agents/enrichment.py
python3 agents/learning_loop.py
python3 agents/chat_agent.py
```

---

## Project Structure

```
cwt-project/
|-- agents/
|   |-- polymarket_scout.py     # Discovers + scores Polymarket wallets
|   |-- kalshi_scout.py         # Fetches top Kalshi markets
|   |-- niche_mapper.py         # Categorizes wallets by topic niche
|   |-- enrichment.py           # Enriches top wallets via Apify
|   |-- learning_loop.py        # Cross-run delta analysis
|   +-- chat_agent.py           # Gemini-powered research chat
|-- data/
|   |-- polymarket_wallets.json # Scored wallet profiles
|   |-- kalshi_markets.json     # Top market data
|   |-- categorized_wallets.json
|   |-- enriched_wallets.json
|   |-- learning_log.json       # Delta report from latest run
|   +-- previous_wallets.json   # Snapshot for next-run comparison
|-- logs/
|   |-- main.log
|   |-- polymarket_scout.log
|   |-- kalshi_scout.log
|   |-- niche_mapper.log
|   |-- enrichment.log
|   |-- chat_agent.log
|   +-- learning_loop.log
|-- main.py                     # Orchestrator + CLI entry point
|-- requirements.txt
|-- SKILL.md                    # Hermes Agent skill definition for pipeline orchestration
|-- .env.example
|-- .gitignore
+-- README.md
```

---

## Environment Variables

| Variable | Required | Description |
|---|---|---|
| `GEMINI_API_KEY` | **Yes** | Google AI Studio key for Gemini 2.5 Flash chat |
| `APIFY_TOKEN` | No | Apify token for Google Search enrichment. Enrichment step is skipped gracefully if not set. |

---

## Sample Outputs

### Polymarket wallet scoring (`data/polymarket_wallets.json`)

```json
{
  "0x6eeb9fbd53ccda4f37abc610c390f098df4edef4": {
    "trade_count": 1,
    "total_volume": 16958.0,
    "win_rate": 1.0,
    "consistency_score": 0.5563,
    "markets_traded": [
      "NBA: Will the Mavericks beat the Grizzlies by more than 5.5 points?"
    ]
  },
  "0xfd26f6ea84e26a82bba775b70133b20a50d1fa1b": {
    "trade_count": 2,
    "total_volume": 9387.0,
    "win_rate": 0.5,
    "consistency_score": 0.5035,
    "markets_traded": [
      "Presidential Election Winner",
      "Will ETH be above $1,200 on July 15?"
    ]
  }
}
```

### Learning loop delta report (`data/learning_log.json`)

```json
{
  "timestamp": "2026-04-12T16:09:24.232571+00:00",
  "is_first_run": false,
  "total_current": 87,
  "total_previous": 87,
  "summary": {
    "rising_count": 3,
    "declining_count": 1,
    "new_count": 5,
    "gone_count": 2
  },
  "rising_wallets": {
    "0x6eeb9fbd53ccda4f37abc610c390f098df4edef4": {
      "previous_score": 0.45,
      "current_score": 0.5563,
      "score_delta": 0.1063,
      "win_rate": 1.0,
      "total_volume": 16958.0
    }
  },
  "recommendation": "Rising wallets to increase confidence in:\n  0x6eeb...def4 score 0.45 -> 0.556 (+0.106), win_rate=100%, vol=$16,958"
}
```

### Wallet category breakdown (from current run)

| Category | Wallets |
|---|---|
| NBA/Sports | 45 |
| Crypto | 11 |
| Politics | 3 |
| Uncategorized | 26 |
| Weather | 1 |
| Economics | 1 |

> See the `data/` directory for full output files after running the pipeline.

---

## Known Limitations and Hard Problems

This section documents real challenges hit during development — not sanitized for a portfolio.

### 1. Polymarket CLOB API requires cryptographic L2 authentication

The primary trade-history endpoint at `clob.polymarket.com/trades` requires EIP-712 signed requests using a secp256k1 private key (L2 auth). This is not a simple API key — you need a funded Polygon wallet and the py-clob-client SDK to sign requests properly.

**Workaround:** Switched entirely to the public Data API (`data-api.polymarket.com`) and Gamma API which require zero authentication and return real wallet position data including PnL, markets traded, and volume.

---

### 2. Polymarket wallet data skews historical

The 87 wallets discovered are primarily from 2021-2022 era Polymarket markets. The Data API surfaces position holders from older resolved markets because the seed addresses come from Gamma API event metadata (submitted_by, marketMakerAddress, resolvedBy fields). Active current traders are harder to surface without authenticated API access.

**Impact:** Consistency scores are based on real historical data but may not reflect current trading activity. This is a data coverage issue, not a bug.

---

### 3. Kalshi public API has no trader identifiers

Kalshi's public trade endpoints return aggregate market data only. Individual user IDs and wallet addresses are not exposed without an authenticated trading account (premium feature).

**Workaround:** Tracked market-level patterns — titles, categories, volume, price history — instead of individual trader profiles. Kalshi data feeds the niche mapper and chat context but not the wallet scoring pipeline.

---

### 4. Kalshi ticker format changed

All currently open Kalshi markets use long exotic ticker formats like `KXMVESPORTSMULTIGAMEEXTENDED-S2026FAE784134DF-A694A5CC175`. These are multi-game parlay markets with a different URL structure than the short standard tickers documented in the API docs (e.g. `HIGHNY-23`).

**Impact:** The `/trades` endpoint returns 404 for all 20 top markets. I implemented an orderbook fallback (`/orderbook`) to at least capture bid depth as an activity signal.

---

### 5. Polymarket is a React SPA — can't be scraped with Cheerio

`apify/web-scraper` uses Cheerio (jQuery parsing of raw HTML). Polymarket is server-side rendered only as a blank shell — all content is injected by React at runtime. Scraping returns an empty page.

**What I tried:** Used `apify/web-scraper` with a custom `pageFunction`. Got repeated failures: `Cannot read properties of undefined (reading 'title')` because `context.page` is Puppeteer API and not available in the Cheerio actor context.

**Workaround:** Removed the web scrape entirely. Google Search enrichment via `apify/google-search-scraper` provides better context anyway — news articles, prediction analysis blogs, and expert commentary are more useful than scraping a closed market's resolved page.

---

### 6. Apify google-search-scraper input format bug

Initial implementation passed `queries` as a Python list: `["market title"]`. The Apify actor requires it as a plain string: `"market title"`. Caused silent failures (actor ran but fetched no results) until the Apify run logs were inspected.

**Fix:** Changed `"queries": [market_title]` to `"queries": market_title`.

---

### 7. Python logging duplicate handler bug

Each agent module sets up its own logger at import time. When `main.py` imports all six agents, and then re-imports them (e.g. via `importlib`), each `addHandler()` call fires again attaching a second handler. Result: every log line prints twice.

**Fix:** Wrapped all handler setup with `if not logger.handlers:` across all agents, preventing duplicate attachment on re-import.

---

### 8. Learning loop shows "stable" on repeated --skip-scraping runs

Running `python3 main.py --skip-scraping` multiple times in a row always reports zero score changes. This confused early testing — looked like the loop was broken.

**Reality:** It is correct behavior. The learning delta is computed from `polymarket_wallets.json` vs `previous_wallets.json`. When skipping scraping, the wallet file does not change. So the delta is always zero. The loop only shows meaningful deltas when a fresh scrape produces different wallet rankings.

---

## The Learning Loop — How It Works

The learning loop (`agents/learning_loop.py`) implements a closed feedback mechanism that tracks wallet performance trends across multiple pipeline runs:

```
Run 1: Scrape → Score → Save to polymarket_wallets.json
       └── Learning Loop: no previous data → save baseline

Run 2: Scrape → Score → Save to polymarket_wallets.json  
       └── Learning Loop: compare against Run 1 snapshot
           ├── Rising wallets (score improved)
           ├── Declining wallets (score dropped)
           ├── New wallets (appeared this run)
           └── Gone wallets (disappeared this run)
       └── Rotate: current → previous_wallets.json

Run 3: Same pattern, compares against Run 2 snapshot
       └── Trends compound across runs
```

This allows you to identify wallets that are **consistently improving** across multiple data pulls — a much stronger signal than a single-run score.

---

## Chat Interface Usage

After the pipeline completes, the chat interface launches automatically:

```
==================================================
Chat Agent Initialized (Type 'quit' or 'exit' to stop)
Model: gemini-2.5-flash
==================================================

You: Which crypto wallets have the highest win rate?
Assistant: Based on the current dataset of 87 profiled wallets, the top
          performers by win rate in the Crypto category are...

You: Which of those are rising in the learning loop?
Assistant: Cross-referencing with the learning_log.json delta report...

You: quit
Goodbye!
```

The Gemini model has access to all collected wallet data, categories, enrichment
context, and learning loop deltas when answering your questions.

---

## Roadmap / Future Work

- [ ] **Authenticated Polymarket access** — implement L2 key signing via py-clob-client to access live trade history and active trader wallets
- [ ] **Time-series scoring** — store daily wallet snapshots and plot score trajectories over weeks
- [ ] **Web dashboard** — replace CLI chat with a browser-based Streamlit or FastAPI UI
- [ ] **Kalshi authenticated API** — access individual trader data with a proper Kalshi account
- [ ] **On-chain verification** — cross-reference Polygon blockchain events to verify wallet trade data
- [ ] **Automated alerts** — webhook notifications when a rising wallet crosses a score threshold
- [ ] **Multi-run statistical significance** — only flag wallets as "rising" after N consecutive improving runs

---
