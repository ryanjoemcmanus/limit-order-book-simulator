"""Run market-making strategy comparison and diagnostics."""

import argparse
import logging
from pathlib import Path

import matplotlib.pyplot as plt

from lob_simulator.adverse_selection import compute_adverse_selection, summarize_adverse_selection
from lob_simulator.experiments import run_strategy_comparison
from lob_simulator.pnl_attribution import calculate_market_making_pnl_attribution, pnl_attribution_to_frame
from lob_simulator.plotting import (
    plot_adverse_selection,
    plot_market_maker_inventory,
    plot_market_maker_quotes,
    plot_pnl_attribution,
    plot_strategy_comparison,
)
from lob_simulator.utils import ensure_output_dirs


def main(verbose: bool = False) -> dict:
    root = Path(__file__).resolve().parents[1]
    figures, tables = ensure_output_dirs(root)
    metrics, details = run_strategy_comparison(regime="balanced", n_events=20_000, seed=42)

    passive = details["Passive Market Maker"]
    skewed = details["Inventory-Aware Imbalance Market Maker"]
    skewed_trades = details["Inventory-Aware Imbalance Market Maker Trades"]
    attribution = calculate_market_making_pnl_attribution(skewed, skewed_trades)
    attribution_df = pnl_attribution_to_frame(attribution)
    adverse = compute_adverse_selection(skewed_trades, skewed)
    adverse_summary = summarize_adverse_selection(adverse)

    metrics.to_csv(tables / "strategy_comparison.csv", index=False)
    passive.to_csv(tables / "passive_market_maker_backtest.csv", index=False)
    skewed.to_csv(tables / "imbalance_skewed_market_maker_backtest.csv", index=False)
    attribution_df.to_csv(tables / "pnl_attribution.csv", index=False)
    adverse_summary.to_csv(tables / "adverse_selection_summary.csv", index=False)

    plot_strategy_comparison(metrics, "total_pnl", figures / "strategy_comparison_total_pnl.png")
    plot_market_maker_inventory(skewed, figures / "market_maker_inventory.png")
    plot_market_maker_quotes(skewed, figures / "market_maker_quotes.png")
    plot_pnl_attribution(attribution_df, figures / "pnl_attribution.png")
    plot_adverse_selection(adverse_summary, figures / "adverse_selection.png")
    plt.close("all")

    result = {
        "strategy_comparison": metrics,
        "pnl_attribution": attribution_df,
        "adverse_selection_summary": adverse_summary,
    }
    if verbose:
        logging.basicConfig(level=logging.INFO, format="%(message)s")
        logging.info({key: value.shape for key, value in result.items()})
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verbose", action="store_true", help="Print output table shapes.")
    args = parser.parse_args()
    main(verbose=args.verbose)
