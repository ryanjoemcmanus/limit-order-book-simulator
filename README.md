# Limit Order Book Simulator & Market-Making Research

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Tests](https://img.shields.io/badge/tests-41%20passed-2ea44f)
![Project type](https://img.shields.io/badge/project%20type-market%20microstructure-6f42c1)

An event-driven Python research project that builds a price-time-priority limit order book and uses synthetic fixed-seed order flow to study imbalance signals, execution costs, market making, adverse selection, PnL attribution, stylized facts, and ETF premium/NAV convergence.

All reported results come from synthetic simulations with fixed random seeds. They are intended for market microstructure research and engineering demonstration only, not live trading or profitability claims.

## Why this matters for quant trading

This project demonstrates limit order book mechanics, order-flow simulation, market signals, execution costs, and backtesting. It also studies adverse selection, inventory-aware market making, and PnL attribution using synthetic, reproducible experiments rather than live-trading claims.

## Key Results

Using `seed=42`, the top-of-book imbalance signal showed positive correlation with future midprice returns across 20,000 synthetic events. Correlation increased from `0.082` at a 1-event horizon to `0.206` at 10 events and `0.313` at 50 events, with about `59.6%` prediction coverage.

The same signal was not enough to make aggressive trading profitable. In the balanced-regime strategy comparison, the spread-crossing imbalance baseline produced `-149.01` net PnL after `68.01` transaction costs across `68` trades.

Passive market making earned `130.40` synthetic PnL across `274` fills, but carried high inventory risk with `782.38` average absolute inventory and `1,000` max absolute inventory. The inventory-aware imbalance market maker earned `124.15` synthetic PnL across `467` fills while reducing max drawdown from `-27.60` to `-3.85`, max absolute inventory from `1,000` to `310`, and adverse-selection cost from `52.85` to `6.62`.

The inventory-aware market maker's PnL attribution reported `225.30` spread capture, `6.62` adverse-selection cost, `92.79` average absolute inventory, `310` max absolute inventory, and `-130` ending inventory. The synthetic ETF premium/NAV strategy ended with `44.30` PnL across `649` trades, `7.09` transaction costs, and `-1.50` max drawdown.

The stylized-facts validator passed `6` of `7` fixed-seed checks. The failed check was the directional-regime imbalance-correlation test, which is retained as an explicit simulator limitation rather than hidden.

## Research Outputs

The README includes the three most useful generated figures for project review. They are produced by `python scripts/generate_report_outputs.py` and saved under `outputs/figures/`.

| Figure | What it shows |
|---|---|
| `imbalance_vs_future_return.png` | Relationship between top-of-book imbalance and future returns. |
| `strategy_comparison_total_pnl.png` | Net result of spread-crossing, passive quoting, and inventory-aware quoting. |
| `market_maker_inventory.png` | Inventory path for the inventory-aware market maker. |

## Overview

The core research question is whether a predictive order-book signal can become tradable edge after execution costs, spread capture, inventory risk, and adverse selection are included.

The project starts with a working limit order book, then layers in order-flow simulation, imbalance features, directional spread-crossing, passive market making, inventory-aware quoting, adverse-selection diagnostics, PnL attribution, stylized-facts validation, and a synthetic ETF premium/NAV experiment.

## Strategy Comparison

The main comparison uses the balanced synthetic regime with 20,000 events and `seed=42`.

| Strategy | Net PnL | Gross PnL | Costs | Trades/Fills | Sharpe | Max Drawdown | Avg Abs Inventory | Max Abs Inventory | Spread Capture | Adverse Selection Cost | Final Inventory |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Spread-Crossing Imbalance | -149.01 | -81.00 | 68.01 | 68 | 0.023 | -149.01 | 972.60 | 1,000 | 0.00 | 0.00 | -1,000 |
| Passive Market Maker | 130.40 | 130.40 | 0.00 | 274 | 0.006 | -27.60 | 782.38 | 1,000 | 129.45 | 52.85 | 880 |
| Inventory-Aware Imbalance Market Maker | 124.15 | 124.15 | 0.00 | 467 | 0.038 | -3.85 | 92.79 | 310 | 225.30 | 6.62 | -130 |

![Strategy comparison total PnL](outputs/figures/strategy_comparison_total_pnl.png)

The important finding is not that one strategy always dominates. The imbalance signal predicts short-horizon synthetic returns, but crossing the spread loses after costs. Passive quoting captures spread but accumulates large inventory exposure. The inventory-aware variant sacrifices a small amount of total PnL in this run while sharply reducing drawdown, inventory concentration, and measured adverse selection.

## Limit Order Book Mechanics

`LimitOrderBook` implements price-time priority with FIFO ordering at each price level. It supports limit buys, limit sells, market buys, market sells, cancellations, partial fills, full fills, best bid/ask tracking, midprice and spread calculation, depth snapshots, and trade history.

Each trade records the aggressor side, fill price, quantity, resting order id, incoming order id, and timestamp. This makes the simulator usable for both market-order execution tests and passive quoting experiments.

## Order Imbalance

Order imbalance is computed as:

```text
Order Imbalance = (Bid Volume - Ask Volume) / (Bid Volume + Ask Volume)
```

Positive imbalance means visible bid-side depth is larger than visible ask-side depth. Negative imbalance means the opposite. The project measures whether this top-of-book pressure predicts future midprice returns over horizons of 1, 5, 10, and 50 events, then tests whether the signal survives realistic trading assumptions.

![Order imbalance vs future return](outputs/figures/imbalance_vs_future_return.png)

## Execution Strategies

`OrderImbalanceStrategy` is the aggressive baseline. It buys at the best ask when imbalance is strongly positive and sells at the best bid when imbalance is strongly negative. The backtester applies transaction costs, position limits, mark-to-market equity, realized PnL, drawdown, win rate, and inventory metrics.

`InventoryAwareMarketMaker` posts passive bid and ask quotes around the midprice. With inventory and imbalance skew disabled, it acts as a passive market maker. With both enabled, it shifts a simple reservation price:

```text
reservation_price = midprice - inventory_adjustment + imbalance_adjustment
```

Long inventory lowers the reservation price to encourage selling and discourage buying. Short inventory raises it. Positive imbalance raises quotes and negative imbalance lowers quotes. This is a simplified inventory-aware quoting heuristic inspired by market-making theory, not a full Avellaneda-Stoikov implementation.

![Inventory-aware market-maker inventory](outputs/figures/market_maker_inventory.png)

## Adverse Selection

Adverse selection is measured by comparing each market-maker fill price to future midprices at horizons 1, 5, 10, and 50. A buy fill is adverse when the future midprice falls below the fill price. A sell fill is adverse when the future midprice rises above the fill price.

In the fixed-seed market-making run, the inventory-aware strategy reduced the adverse-selection cost reported in the strategy table to `6.62`, compared with `52.85` for the passive market maker.

## PnL Attribution

The project decomposes market-making results into gross PnL, net PnL, spread capture, inventory mark-to-market, transaction costs, adverse-selection proxy, number of fills, average inventory, max inventory, ending inventory, and an inventory penalty proxy.

The attribution is approximate because the simulator is synthetic and intentionally compact. It is still useful because it separates "made money" from why the strategy made or lost money.

## Stylized Facts

`validate_stylized_facts` checks whether the synthetic regimes behave as intended. The fixed-seed validation passed checks for higher volatility variance, wider low-liquidity spreads, buy-pressure drift, sell-pressure drift, transaction-cost drag, and inventory risk. The directional-regime imbalance-correlation check failed with a measured 10-event correlation of `-0.116`, which is documented as a limitation of the current synthetic generator.

## Synthetic ETF Premium/NAV Arbitrage

The ETF module simulates five synthetic underlying assets, computes a weighted NAV, creates a noisy ETF midprice, and backtests a premium/discount convergence strategy. The fixed-seed run produced `44.30` final PnL across `649` trades with `7.09` transaction costs.

This is a toy ETF research extension, not a production ETF arbitrage system. It shows how NAV, premium/discount, threshold-based execution, transaction costs, and mark-to-market PnL can be wired into the same research workflow.

## Installation

```bash
python -m pip install -e .
```

For development and testing:

```bash
python -m pip install -e ".[dev]"
```

## Usage

Generate every table and figure used by the README:

```bash
python scripts/generate_report_outputs.py --verbose
```

Run individual experiments:

```bash
python scripts/run_order_book_demo.py --verbose
python scripts/run_simulation.py --verbose
python scripts/run_imbalance_experiment.py --verbose
python scripts/run_market_making_experiment.py --verbose
python scripts/run_stylized_facts_validation.py --verbose
python scripts/run_etf_arbitrage_experiment.py --verbose
```

Outputs are written to `outputs/tables/` and `outputs/figures/`.

## Testing

Run the full test suite with:

```bash
python -m pytest
```

The suite currently contains 41 tests. It covers order insertion, cancellation, best bid/ask, spread, midprice, market-order matching, crossing limit orders, partial fills, FIFO priority, imbalance feature formulas, future returns, signal generation, position limits, transaction costs, equity updates, missing quote handling, market-maker quote validity, inventory skew, imbalance skew, max inventory controls, stale quote cancellation, market-making backtest state, adverse-selection summaries, PnL-attribution keys, experiment output schemas, ETF NAV/premium/backtest fields, and stylized-facts output schema.

Latest local verification:

```text
41 passed
```

## Repository Structure

```text
limit-order-book-simulator/
|-- src/lob_simulator/
|   |-- order_book.py
|   |-- order_flow.py
|   |-- features.py
|   |-- strategy.py
|   |-- backtest.py
|   |-- market_maker.py
|   |-- market_making_backtest.py
|   |-- adverse_selection.py
|   |-- pnl_attribution.py
|   |-- stylized_facts.py
|   |-- etf_arbitrage.py
|   `-- plotting.py
|-- scripts/
|-- tests/
|-- outputs/
`-- notebooks/
```

## Limitations

The simulator uses synthetic order flow, simplified queue position, no latency model, simplified market impact, no real exchange data, approximate PnL attribution, no calibration to live market data, and a simplified ETF NAV model. Current results should be read as reproducible research outputs from a controlled synthetic environment.

## Future Work

Natural extensions include real LOBSTER or crypto order-book data, Hawkes-process order arrivals, a full Avellaneda-Stoikov model, explicit queue-position modeling, latency and slippage, empirical calibration of synthetic regimes, real ETF constituent/NAV data, cross-asset arbitrage, and reinforcement-learning market-making experiments.
