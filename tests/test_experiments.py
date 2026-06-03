from lob_simulator.experiments import (
    run_imbalance_predictiveness_experiment,
    run_regime_comparison,
    run_threshold_sweep,
)


def test_regime_comparison_returns_dataframe():
    metrics, combined = run_regime_comparison(["balanced"], n_events=100, seed=1)
    assert not metrics.empty
    assert not combined.empty


def test_threshold_sweep_returns_dataframe():
    results = run_threshold_sweep([0.1, 0.2], n_events=100, seed=1)
    assert list(results["threshold"]) == [0.1, 0.2]


def test_imbalance_experiment_returns_correlations_and_buckets():
    correlations, buckets = run_imbalance_predictiveness_experiment(n_events=150, seed=1)
    assert not correlations.empty
    assert not buckets.empty
