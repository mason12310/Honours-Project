"""
Learning Loop Agent
Compares current pipeline run against previous run to track wallet consistency trends.

On each run it:
  1. Loads previous_wallets.json (backup from last run)
  2. Compares against current polymarket_wallets.json
  3. Computes score_delta, rising/declining/new/gone wallets
  4. Saves a structured report to data/learning_log.json
  5. Rotates current → previous for the next run
"""
import json
import logging
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any

# Setup logging
Path("logs").mkdir(exist_ok=True)
logger = logging.getLogger("learning_loop")
if not logger.handlers:
    logger.setLevel(logging.INFO)
    fh = logging.FileHandler("logs/learning_loop.log")
    ch = logging.StreamHandler()
    formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    fh.setFormatter(formatter)
    ch.setFormatter(formatter)
    logger.addHandler(fh)
    logger.addHandler(ch)


class LearningLoop:
    def __init__(self):
        self.data_dir     = Path("data")
        self.current_file  = self.data_dir / "polymarket_wallets.json"
        self.previous_file = self.data_dir / "previous_wallets.json"
        self.log_file      = self.data_dir / "learning_log.json"

    # ------------------------------------------------------------------ #
    #  Helpers                                                             #
    # ------------------------------------------------------------------ #

    def _load(self, path: Path) -> Dict[str, Any]:
        if not path.exists():
            return {}
        try:
            with open(path) as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Failed to load {path}: {e}")
            return {}

    def _save(self, path: Path, data: Any) -> None:
        with open(path, "w") as f:
            json.dump(data, f, indent=2)

    # ------------------------------------------------------------------ #
    #  Core comparison                                                     #
    # ------------------------------------------------------------------ #

    def compare(self, previous: Dict, current: Dict) -> Dict[str, Any]:
        prev_keys = set(previous.keys())
        curr_keys = set(current.keys())

        rising    = {}
        declining = {}
        new       = {}
        gone      = {}

        # Wallets in both runs — compare scores
        for addr in prev_keys & curr_keys:
            prev_score = previous[addr].get("consistency_score", 0)
            curr_score = current[addr].get("consistency_score", 0)
            delta = round(curr_score - prev_score, 4)

            entry = {
                "address":       addr,
                "previous_score": prev_score,
                "current_score":  curr_score,
                "score_delta":    delta,
                "trade_count":    current[addr].get("trade_count", 0),
                "total_volume":   current[addr].get("total_volume", 0),
                "win_rate":       current[addr].get("win_rate", 0),
                "markets_traded": current[addr].get("markets_traded", []),
            }

            if delta > 0:
                rising[addr] = entry
            elif delta < 0:
                declining[addr] = entry
            # delta == 0 → steady, skip from highlights

        # Brand-new wallets
        for addr in curr_keys - prev_keys:
            new[addr] = {
                "address":      addr,
                "current_score": current[addr].get("consistency_score", 0),
                "trade_count":   current[addr].get("trade_count", 0),
                "total_volume":  current[addr].get("total_volume", 0),
                "win_rate":      current[addr].get("win_rate", 0),
                "markets_traded": current[addr].get("markets_traded", []),
            }

        # Wallets that vanished
        for addr in prev_keys - curr_keys:
            gone[addr] = {
                "address":        addr,
                "last_score":     previous[addr].get("consistency_score", 0),
                "last_trade_count": previous[addr].get("trade_count", 0),
            }

        return rising, declining, new, gone

    # ------------------------------------------------------------------ #
    #  Recommendation builder                                              #
    # ------------------------------------------------------------------ #

    def build_recommendation(self, rising, declining, new, current) -> str:
        lines = []

        if rising:
            top_rising = sorted(rising.values(), key=lambda x: x["score_delta"], reverse=True)[:3]
            lines.append("🔼 TOP RISING wallets to increase confidence in:")
            for w in top_rising:
                lines.append(
                    f"  {w['address']} — score {w['previous_score']} → {w['current_score']} "
                    f"(+{w['score_delta']:.4f}), win_rate={w['win_rate']*100:.0f}%, "
                    f"vol=${w['total_volume']:,.0f}"
                )

        if declining:
            top_declining = sorted(declining.values(), key=lambda x: x["score_delta"])[:3]
            lines.append("🔽 DECLINING wallets to reduce confidence in:")
            for w in top_declining:
                lines.append(
                    f"  {w['address']} — score {w['previous_score']} → {w['current_score']} "
                    f"({w['score_delta']:.4f})"
                )

        if new:
            top_new = sorted(new.values(), key=lambda x: x["current_score"], reverse=True)[:3]
            lines.append("🆕 NEW wallets worth watching:")
            for w in top_new:
                lines.append(
                    f"  {w['address']} — score={w['current_score']}, "
                    f"trades={w['trade_count']}, win_rate={w['win_rate']*100:.0f}%"
                )

        if not lines:
            lines.append("No significant changes detected since last run. Scores are stable.")

        return "\n".join(lines)

    # ------------------------------------------------------------------ #
    #  Main run                                                            #
    # ------------------------------------------------------------------ #

    def run(self) -> Dict[str, Any]:
        logger.info("=== Learning Loop starting ===")

        # Load both snapshots
        current  = self._load(self.current_file)
        previous = self._load(self.previous_file)

        if not current:
            logger.warning("No current wallet data found — skipping learning loop.")
            return {}

        is_first_run = not bool(previous)
        if is_first_run:
            logger.info("No previous snapshot found — this is the first run. Saving baseline.")

        # Compare
        rising, declining, new, gone = self.compare(previous, current)

        logger.info(
            f"Comparison: {len(rising)} rising, {len(declining)} declining, "
            f"{len(new)} new, {len(gone)} gone"
        )

        # Build recommendation text
        recommendation = self.build_recommendation(rising, declining, new, current)

        # Assemble report
        report = {
            "timestamp":         datetime.now(timezone.utc).isoformat(),
            "is_first_run":      is_first_run,
            "total_current":     len(current),
            "total_previous":    len(previous),
            "summary": {
                "rising_count":   len(rising),
                "declining_count": len(declining),
                "new_count":       len(new),
                "gone_count":      len(gone),
            },
            "rising_wallets":    rising,
            "declining_wallets": declining,
            "new_wallets":       new,
            "gone_wallets":      gone,
            "recommendation":    recommendation,
        }

        # Save report
        self._save(self.log_file, report)
        logger.info(f"Learning report saved → {self.log_file}")

        # Print recommendation to terminal
        logger.info("\n" + recommendation)

        # Rotate current → previous for next run
        shutil.copy2(self.current_file, self.previous_file)
        logger.info(f"Snapshot rotated: {self.current_file} → {self.previous_file}")

        return report


if __name__ == "__main__":
    loop = LearningLoop()
    loop.run()
