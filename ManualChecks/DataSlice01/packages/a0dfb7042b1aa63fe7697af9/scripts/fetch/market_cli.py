from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

SKILL_SCRIPTS_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = SKILL_SCRIPTS_ROOT.parents[2]

if __package__ in (None, ""):
    sys.path.append(str(SKILL_SCRIPTS_ROOT))
    from fetch.storage import ArchiveResult, archive_raw_payload
else:
    from .storage import ArchiveResult, archive_raw_payload


DEFAULT_HISTORY_CLI = SKILL_SCRIPTS_ROOT / "futures_history.py"


def build_market_cli_command(
    *,
    python_bin: str,
    cli_path: Path,
    market: str,
    symbol: str,
    interval: str,
    count: int | None = None,
    start: str | None = None,
    end: str | None = None,
) -> list[str]:
    command = [python_bin, str(cli_path), market, symbol, interval]
    if count is not None:
        command.extend(["--count", str(count)])
    if start:
        command.extend(["--start", start])
    if end:
        command.extend(["--end", end])
    return command


def archive_market_cli_output(
    *,
    root: Path,
    market: str,
    symbol: str,
    interval: str,
    output_text: str,
    command: list[str],
    count: int | None = None,
    start: str | None = None,
    end: str | None = None,
) -> ArchiveResult:
    return archive_raw_payload(
        root=root,
        group="market_cli",
        source_name=market,
        artifact_name=f"{symbol}_{interval}",
        payload=output_text.encode("utf-8"),
        source_url="local_cli",
        extension=".csv",
        content_type="text/csv",
        trust_tier="A",
        status="parsed",
        extra_metadata={
            "market": market,
            "symbol": symbol,
            "interval": interval,
            "count": count,
            "start": start,
            "end": end,
            "command": command,
        },
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run the local futures_history.py CLI and archive its CSV output."
    )
    parser.add_argument("market", choices=["domestic", "intl"])
    parser.add_argument("symbol")
    parser.add_argument("interval")
    parser.add_argument("--count", type=int)
    parser.add_argument("--start")
    parser.add_argument("--end")
    parser.add_argument("--python-bin", default="python3")
    parser.add_argument("--cli-path", type=Path, default=DEFAULT_HISTORY_CLI)
    parser.add_argument(
        "--output-root",
        type=Path,
        default=REPO_ROOT / "data" / "raw",
    )
    args = parser.parse_args()

    command = build_market_cli_command(
        python_bin=args.python_bin,
        cli_path=args.cli_path,
        market=args.market,
        symbol=args.symbol,
        interval=args.interval,
        count=args.count,
        start=args.start,
        end=args.end,
    )
    result = subprocess.run(
        command,
        check=True,
        text=True,
        capture_output=True,
    )
    archived = archive_market_cli_output(
        root=args.output_root,
        market=args.market,
        symbol=args.symbol,
        interval=args.interval,
        output_text=result.stdout,
        command=command,
        count=args.count,
        start=args.start,
        end=args.end,
    )
    print(archived.raw_file_path)
    print(archived.metadata_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
