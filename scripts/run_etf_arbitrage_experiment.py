"""Run synthetic ETF premium/NAV arbitrage experiment."""

import argparse
import logging
from pathlib import Path

import matplotlib.pyplot as plt

from lob_simulator.etf_arbitrage import run_etf_arbitrage_experiment
from lob_simulator.plotting import plot_etf_premium_discount, plot_etf_strategy_pnl
from lob_simulator.utils import ensure_output_dirs


def main(verbose: bool = False) -> dict:
    root = Path(__file__).resolve().parents[1]
    figures, tables = ensure_output_dirs(root)
    data, backtest = run_etf_arbitrage_experiment(seed=42)
    data.to_csv(tables / "etf_synthetic_data.csv", index=False)
    backtest.to_csv(tables / "etf_arbitrage_backtest.csv", index=False)
    plot_etf_premium_discount(data, figures / "etf_premium_discount.png")
    plot_etf_strategy_pnl(backtest, figures / "etf_strategy_pnl.png")
    plt.close("all")
    metrics = backtest.attrs.get("metrics", {})
    if verbose:
        logging.basicConfig(level=logging.INFO, format="%(message)s")
        logging.info(metrics)
    return metrics


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verbose", action="store_true", help="Print summary metrics.")
    args = parser.parse_args()
    main(verbose=args.verbose)
