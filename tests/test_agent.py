"""Sanity tests for the agent's toolkit wiring."""

import agent


def test_registry_matches_declarations():
    """Every tool the model is told about must have a real function behind it."""
    declared = {d.name for d in agent._TOOL_DECLARATIONS}
    registered = set(agent._TOOL_REGISTRY)
    assert declared == registered == {"search_web", "visit_page", "write_code", "analyze_image"}


def test_registry_values_are_callable():
    assert all(callable(fn) for fn in agent._TOOL_REGISTRY.values())


def test_turn_limit_is_bounded():
    assert 1 <= agent.MAX_TURNS <= 20
