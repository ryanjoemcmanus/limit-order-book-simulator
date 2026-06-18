# Limit Order Book Simulator & Market-Making Research

## Overview

This project is a Python market microstructure research lab. It starts with a price-time-priority limit order book simulator and extends into spread-crossing signal research, passive market making, inventory-aware quoting, adverse selection analysis, PnL attribution, stylized facts validation, and a synthetic ETF premium/NAV arbitrage experiment.

The core research question:

> A predictive signal is not automatically a profitable trading strategy. Execution, transaction costs, inventory, spread capture, and adverse selection determine whether a signal becomes tradable edge.

## Key Results

- Built a price-time-priority matching engine supporting limit orders, market
  orders, cancellations, partial fills, FIFO execution, depth tracking, and
  complete trade histories.
- Increased the correlation between top-of-book imbalance and future synthetic
  midprice returns from approximately `0.08` in the balanced regime to
  approximately `0.31` under directional order-flow conditions.
- Demonstrated that a predictive imbalance signal can remain unprofitable when
  implemented through naive spread crossing after transaction costs.
- Compared spread-crossing, passive market-making, and inventory-aware quoting
  using net PnL, drawdown, fill count, inventory exposure, spread capture, and
  adverse-selection metrics.
- Extended the simulator with a synthetic ETF premium/NAV convergence strategy
  and stylized-facts validation across multiple market regimes.

> All reported results are generated from synthetic data with fixed random
> seeds and should be interpreted as controlled research experiments rather
> than estimates of live trading performance.

## Why this project matters for quantitative trading

Electronic market making is about liquidity provision under uncertainty. A market maker earns the bid-ask spread only if spread capture is not overwhelmed by adverse selection, execution costs, inventory risk, and market impact. This project connects order flow, short-horizon prediction, inventory control, PnL attribution, and ETF trading concepts in a local synthetic research environment.

## Market microstructure background

A limit order book stores outstanding buy and sell interest. The best bid is the highest resting buy price. The best ask is the lowest resting sell price. The spread is best ask minus best bid, and the midprice is the average of best bid and best ask. Market orders consume liquidity, limit orders provide liquidity, and cancellations remove liquidity.

## Original Finding

The original imbalance experiment showed positive correlation between top-of-book imbalance and future midprice returns in the synthetic market. The naive spread-crossing strategy still lost after costs in the default balanced regime. That motivated the market-making extension: instead of always crossing the spread, compare passive quoting strategies that try to earn spread while managing inventory and adverse selection.

## Limit Order Book Mechanics

`LimitOrderBook` supports limit buys, limit sells, market buys, market sells, cancellations, partial fills, full fills, FIFO priority at each price level, best bid/ask tracking, depth, snapshots, and trade history. Each trade records the aggressor side, fill price, quantity, resting order id, and incoming order id.

## Order Imbalance Signal

```text
Order Imbalance = (Bid Volume - Ask Volume) / (Bid Volume + Ask Volume)
```

Positive imbalance means more visible bid-side liquidity. Negative imbalance means more visible ask-side liquidity. Large imbalance may indicate short-horizon pressure on the midprice, but it still must be evaluated after realistic execution assumptions.

## Spread-Crossing Strategy

`OrderImbalanceStrategy` buys at the best ask when imbalance is strongly positive and sells at the best bid when imbalance is strongly negative. The backtester applies transaction costs and inventory limits. This is intentionally simple and acts as the baseline.

## Passive Market Making

`InventoryAwareMarketMaker` can run with imbalance and inventory skew disabled to quote passively on both sides around the midprice. This strategy tries to capture spread instead of crossing it, but it can be picked off when future prices move against its fills.

## Inventory-Aware Quoting

The inventory-aware version shifts a reservation price using a simple heuristic:

```text
reservation_price = midprice - inventory_adjustment + imbalance_adjustment
```

Long inventory lowers the reservation price, making asks more aggressive and bids less aggressive. Short inventory raises it. Positive imbalance raises quotes; negative imbalance lowers them. This is a simplified inventory-aware quoting heuristic inspired by core market-making ideas, not a full Avellaneda-Stoikov implementation.

## Adverse Selection

Adverse selection occurs when a market maker gets filled just before the market moves against the position. This project measures fill quality by comparing fill prices to future midprices across horizons 1, 5, 10, and 50. A buy fill is adverse when future midprice is below the fill price; a sell fill is adverse when future midprice is above the fill price.

## PnL Attribution

The project separates or approximates spread capture, inventory PnL, adverse selection cost, transaction costs, and net PnL. The attribution is deliberately approximate because this is a synthetic educational simulator, but it makes the trade-offs visible.

## Stylized Facts Validation

`validate_stylized_facts` checks whether the synthetic regimes behave as expected: high-volatility return variance, low-liquidity spreads, directional drift under buy/sell pressure, cost drag, imbalance predictiveness, and inventory risk. Failed checks are retained because simulator limitations are part of honest model validation.

## Synthetic ETF Premium/NAV Arbitrage

The ETF module simulates five synthetic underlying assets, computes a weighted synthetic NAV, creates a noisy ETF midprice, and backtests a premium/discount convergence strategy. It connects the simulator to ETF premium/NAV concepts but is not a production ETF arbitrage model.

## Repository Structure

```text
limit-order-book-simulator/
|-- src/lob_simulator/
|   |-- order_book.py
|   |-- order_flow.py
|   |-- strategy.py
|   |-- market_maker.py
|   |-- market_making_backtest.py
|   |-- adverse_selection.py
|   |-- pnl_attribution.py
|   |-- stylized_facts.py
|   `-- etf_arbitrage.py
|-- scripts/
|-- tests/
|-- outputs/
`-- notebooks/
```

## Installation

```bash
python -m pip install -e .
```

For development:

```bash
python -m pip install -e ".[dev]"
```

## Usage

Run tests:

```bash
python -m pytest
```

Generate outputs:

```bash
python scripts/generate_report_outputs.py
```

Run individual experiments:

```bash
python scripts/run_order_book_demo.py
python scripts/run_simulation.py
python scripts/run_imbalance_experiment.py
python scripts/run_market_making_experiment.py
python scripts/run_stylized_facts_validation.py
python scripts/run_etf_arbitrage_experiment.py
```

Scripts are quiet by default and write outputs to `outputs/tables/` and `outputs/figures/`. Add `--verbose` for compact console summaries.

## Strategy Comparison

The experiments compare three execution approaches:

| Strategy | Execution Style | Main Objective |
|---|---|---|
| Spread Crossing | Aggressive | Trade directly on the imbalance signal |
| Passive Market Maker | Passive | Capture bid-ask spread |
| Inventory-Aware Market Maker | Passive and skewed | Capture spread while controlling inventory |

The generated comparison includes:

- Net and gross PnL
- Transaction costs
- Sharpe ratio
- Maximum drawdown
- Fill count
- Average and maximum inventory
- Estimated spread capture
- Estimated adverse-selection cost
- Final inventory

The central result is that signal predictiveness alone is insufficient. A
strategy must also overcome spread costs, adverse selection, transaction costs,
and inventory risk.

## Limitations

- Synthetic order flow
- Simplified fill model
- Simplified queue position
- No latency model
- No real exchange data
- Approximate PnL attribution
- Simplified ETF NAV model
- Not production trading software

## Future Extensions

- Real LOBSTER or crypto order book data
- Hawkes process order arrivals
- Full Avellaneda-Stoikov quoting model
- Queue position modeling
- Latency and slippage model
- Reinforcement learning market maker
- Real ETF constituent/NAV data
- Cross-asset arbitrage
- Calibration to empirical stylized facts
