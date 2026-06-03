"""Generate all CSV and figure outputs referenced by the README."""

import argparse

from run_imbalance_experiment import main as run_imbalance_experiment
from run_etf_arbitrage_experiment import main as run_etf_arbitrage_experiment
from run_market_making_experiment import main as run_market_making_experiment
from run_order_book_demo import main as run_order_book_demo
from run_simulation import main as run_simulation
from run_stylized_facts_validation import main as run_stylized_facts_validation


def main(verbose: bool = False) -> None:
    run_order_book_demo(verbose=verbose)
    run_simulation(verbose=verbose)
    run_imbalance_experiment(verbose=verbose)
    run_market_making_experiment(verbose=verbose)
    run_stylized_facts_validation(verbose=verbose)
    run_etf_arbitrage_experiment(verbose=verbose)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verbose", action="store_true", help="Print compact summaries while generating outputs.")
    args = parser.parse_args()
    main(verbose=args.verbose)
