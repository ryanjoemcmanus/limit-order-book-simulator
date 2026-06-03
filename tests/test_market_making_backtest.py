from lob_simulator.market_maker import InventoryAwareMarketMaker
from lob_simulator.market_making_backtest import MarketMakingBacktester
from lob_simulator.order_book import LimitOrderBook
from lob_simulator.order_flow import OrderFlowSimulator


def test_market_making_backtester_returns_state_columns():
    book = LimitOrderBook()
    sim = OrderFlowSimulator(seed=1)
    sim.initialize_book(book)
    mm = InventoryAwareMarketMaker(quote_refresh_interval=1)
    result = MarketMakingBacktester(book, sim, mm, n_events=200, regime="balanced").run()
    assert not result.empty
    for column in ["inventory", "cash", "equity", "transaction_costs"]:
        assert column in result.columns
    assert (result["transaction_costs"] >= 0).all()


def test_fills_update_inventory_when_fills_occur():
    book = LimitOrderBook()
    sim = OrderFlowSimulator(seed=2)
    sim.initialize_book(book)
    mm = InventoryAwareMarketMaker(quote_refresh_interval=1, base_spread_ticks=1)
    backtester = MarketMakingBacktester(book, sim, mm, n_events=1000, regime="high_volatility")
    result = backtester.run()
    if result["number_of_fills"].iloc[-1] > 0:
        assert result["inventory"].abs().max() > 0
