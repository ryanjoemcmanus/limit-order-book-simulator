"""Run a balanced-regime simulation and strategy backtest."""

import argparse
import logging
from pathlib import Path

import matplotlib.pyplot as plt

from lob_simulator.backtest import Backtester
from lob_simulator.metrics import calculate_pnl_metrics
from lob_simulator.order_book import LimitOrderBook
from lob_simulator.order_flow import OrderFlowSimulator
from lob_simulator.plotting import plot_cumulative_pnl, plot_midprice, plot_order_imbalance, plot_position, plot_spread
from lob_simulator.strategy import OrderImbalanceStrategy
from lob_simulator.utils import ensure_output_dirs


def main(verbose: bool = False) -> dict:
    root = Path(__file__).resolve().parents[1]
    figures, tables = ensure_output_dirs(root)

    book = LimitOrderBook()
    simulator = OrderFlowSimulator(seed=42)
    simulator.initialize_book(book)
    features = simulator.run(book, n_events=10_000, regime="balanced")
    strategy = OrderImbalanceStrategy()
    backtest = Backtester(features, strategy).run()
    metrics = calculate_pnl_metrics(backtest)

    features.to_csv(tables / "simulation_features.csv", index=False)
    backtest.to_csv(tables / "backtest_results.csv", index=False)
    plot_midprice(features, figures / "midprice.png")
    plot_spread(features, figures / "spread.png")
    plot_order_imbalance(features, figures / "order_imbalance.png")
    plot_cumulative_pnl(backtest, figures / "cumulative_pnl.png")
    plot_position(backtest, figures / "position.png")
    plt.close("all")

    if verbose:
        logging.basicConfig(level=logging.INFO, format="%(message)s")
        logging.info(metrics)
    return metrics


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verbose", action="store_true", help="Print summary metrics.")
    args = parser.parse_args()
    main(verbose=args.verbose)
