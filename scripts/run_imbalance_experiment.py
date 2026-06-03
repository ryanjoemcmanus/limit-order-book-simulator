"""Run order imbalance research experiments."""

import argparse
import logging
from pathlib import Path

import matplotlib.pyplot as plt

from lob_simulator.experiments import (
    run_imbalance_predictiveness_experiment,
    run_regime_comparison,
    run_threshold_sweep,
)
from lob_simulator.features import add_future_returns
from lob_simulator.order_book import LimitOrderBook
from lob_simulator.order_flow import OrderFlowSimulator
from lob_simulator.plotting import (
    plot_bucketed_returns,
    plot_imbalance_vs_future_return,
    plot_regime_comparison,
    plot_threshold_sweep,
)
from lob_simulator.utils import ensure_output_dirs


def main(verbose: bool = False) -> dict:
    root = Path(__file__).resolve().parents[1]
    figures, tables = ensure_output_dirs(root)

    correlations, buckets = run_imbalance_predictiveness_experiment(n_events=20_000, seed=42)
    thresholds = run_threshold_sweep([0.10, 0.20, 0.25, 0.30, 0.40, 0.50], n_events=10_000, seed=42)
    regimes, _ = run_regime_comparison(
        ["balanced", "buy_pressure", "sell_pressure", "high_volatility", "low_liquidity"],
        n_events=10_000,
        seed=42,
    )

    correlations.to_csv(tables / "imbalance_correlations.csv", index=False)
    buckets.to_csv(tables / "imbalance_bucketed_returns.csv", index=False)
    thresholds.to_csv(tables / "threshold_sweep.csv", index=False)
    regimes.to_csv(tables / "regime_comparison.csv", index=False)

    book = LimitOrderBook()
    simulator = OrderFlowSimulator(seed=42)
    simulator.initialize_book(book)
    df = add_future_returns(simulator.run(book, n_events=5_000, regime="balanced"), [10])
    plot_imbalance_vs_future_return(df.dropna(), 10, figures / "imbalance_vs_future_return.png")
    plot_bucketed_returns(buckets[buckets["horizon"] == 10], figures / "bucketed_returns.png")
    plot_threshold_sweep(thresholds, figures / "threshold_sweep.png")
    plot_regime_comparison(regimes, "total_pnl", figures / "regime_comparison_total_pnl.png")
    plot_regime_comparison(regimes, "sharpe_ratio", figures / "regime_comparison_sharpe_ratio.png")
    plt.close("all")

    result = {"correlations": correlations, "thresholds": thresholds, "regimes": regimes}
    if verbose:
        logging.basicConfig(level=logging.INFO, format="%(message)s")
        logging.info({key: value.shape for key, value in result.items()})
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verbose", action="store_true", help="Print output table shapes.")
    args = parser.parse_args()
    main(verbose=args.verbose)
