from lob_simulator.stylized_facts import validate_stylized_facts


def test_stylized_facts_returns_required_columns_and_boolean_passed():
    facts = validate_stylized_facts(n_events=300, seed=1)
    required = {"stylized_fact", "expected_behavior", "measured_value", "benchmark_value", "passed", "notes"}
    assert required.issubset(facts.columns)
    assert facts["passed"].dtype == bool
    assert len(facts) >= 7
