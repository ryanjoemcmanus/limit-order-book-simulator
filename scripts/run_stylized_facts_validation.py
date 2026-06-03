"""Run stylized-facts validation for synthetic regimes."""

import argparse
import logging
from pathlib import Path

import matplotlib.pyplot as plt

from lob_simulator.plotting import plot_stylized_facts_validation
from lob_simulator.stylized_facts import validate_stylized_facts
from lob_simulator.utils import ensure_output_dirs


def main(verbose: bool = False):
    root = Path(__file__).resolve().parents[1]
    figures, tables = ensure_output_dirs(root)
    facts = validate_stylized_facts(n_events=20_000, seed=42)
    facts.to_csv(tables / "stylized_facts_validation.csv", index=False)
    plot_stylized_facts_validation(facts, figures / "stylized_facts_validation.png")
    plt.close("all")
    if verbose:
        logging.basicConfig(level=logging.INFO, format="%(message)s")
        logging.info(facts[["stylized_fact", "passed"]].to_string(index=False))
    return facts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verbose", action="store_true", help="Print validation pass/fail summary.")
    args = parser.parse_args()
    main(verbose=args.verbose)
