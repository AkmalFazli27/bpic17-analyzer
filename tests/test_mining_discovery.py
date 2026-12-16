from __future__ import annotations

import time

import pm4py
import pytest

from bpic17.mining import discovery
from bpic17.mining.discovery import (
    DiscoveryError,
    format_marking,
    model_structure_counts,
    run_alpha,
    run_heuristics,
    run_inductive,
)
from bpic17.mining.preprocess import prepare_log


@pytest.fixture
def prepared_basic(basic_log):
    return prepare_log(basic_log)


def test_run_alpha_returns_model(prepared_basic):
    result = run_alpha(prepared_basic)

    assert result.algorithm == "alpha"
    assert result.params == {}
    assert result.n_cases == prepared_basic.n_cases
    assert result.n_events == prepared_basic.n_events
    assert result.data_signature == prepared_basic.signature
    assert result.pm4py_version == pm4py.__version__
    assert result.net is not None
    assert result.im
    assert result.fm
    assert result.discovery_seconds > 0


def test_run_inductive_default_noise_threshold(prepared_basic):
    result = run_inductive(prepared_basic)

    assert result.algorithm == "inductive"
    assert result.params == {"noise_threshold": 0.0}
    assert result.data_signature == prepared_basic.signature
    assert result.net is not None and result.im and result.fm


def test_run_inductive_custom_noise_threshold(prepared_basic):
    result = run_inductive(prepared_basic, noise_threshold=0.25)

    assert result.params == {"noise_threshold": 0.25}


def test_run_inductive_rejects_out_of_range(prepared_basic):
    with pytest.raises(ValueError):
        run_inductive(prepared_basic, noise_threshold=-0.1)
    with pytest.raises(ValueError):
        run_inductive(prepared_basic, noise_threshold=1.1)


def test_discovery_seconds_measures_call_only(prepared_basic, monkeypatch):
    original = discovery.pm4py.discover_petri_net_alpha

    def slow(log):
        time.sleep(0.05)
        return original(log)

    monkeypatch.setattr(discovery.pm4py, "discover_petri_net_alpha", slow)

    result = run_alpha(prepared_basic)

    assert 0.04 <= result.discovery_seconds < 0.5


def test_run_alpha_wraps_errors(prepared_basic, monkeypatch):
    def boom(log):
        raise RuntimeError("boom")

    monkeypatch.setattr(discovery.pm4py, "discover_petri_net_alpha", boom)

    with pytest.raises(DiscoveryError) as excinfo:
        run_alpha(prepared_basic)

    message = str(excinfo.value)
    assert "alpha" in message.lower()
    assert "boom" in message


def test_run_inductive_wraps_errors(prepared_basic, monkeypatch):
    def boom(log, noise_threshold=0.0):
        raise RuntimeError("rusak")

    monkeypatch.setattr(
        discovery.pm4py, "discover_petri_net_inductive", boom
    )

    with pytest.raises(DiscoveryError) as excinfo:
        run_inductive(prepared_basic)

    assert "inductive" in str(excinfo.value).lower()


def test_run_alpha_rejects_non_prepared():
    with pytest.raises(TypeError):
        run_alpha(object())
    with pytest.raises(TypeError):
        run_inductive({"log": []})


def test_run_alpha_and_inductive_share_signature(prepared_basic):
    alpha = run_alpha(prepared_basic)
    heuristics = run_heuristics(prepared_basic)
    inductive = run_inductive(prepared_basic)

    assert alpha.data_signature == heuristics.data_signature == inductive.data_signature
    assert alpha.n_cases == heuristics.n_cases == inductive.n_cases
    assert alpha.n_events == heuristics.n_events == inductive.n_events


def test_run_heuristics_default_and_custom_params(prepared_basic):
    default_res = run_heuristics(prepared_basic)
    assert default_res.algorithm == "heuristics"
    assert default_res.params == {
        "dependency_threshold": 0.5,
        "and_threshold": 0.65,
        "loop_two_threshold": 0.5,
    }
    assert default_res.net is not None and default_res.im and default_res.fm

    custom_res = run_heuristics(
        prepared_basic,
        dependency_threshold=0.7,
        and_threshold=0.8,
        loop_two_threshold=0.4,
    )
    assert custom_res.params == {
        "dependency_threshold": 0.7,
        "and_threshold": 0.8,
        "loop_two_threshold": 0.4,
    }


def test_run_heuristics_validation_and_error_wrapping(prepared_basic, monkeypatch):
    with pytest.raises(TypeError):
        run_heuristics(object())
    with pytest.raises(ValueError):
        run_heuristics(prepared_basic, dependency_threshold=1.5)
    with pytest.raises(ValueError):
        run_heuristics(prepared_basic, and_threshold=-0.1)

    def boom(log, **kwargs):
        raise RuntimeError("heuristics boom")

    monkeypatch.setattr(discovery.pm4py, "discover_petri_net_heuristics", boom)
    with pytest.raises(DiscoveryError, match="heuristics"):
        run_heuristics(prepared_basic)


def test_model_structure_counts(prepared_basic):
    result = run_alpha(prepared_basic)
    counts = model_structure_counts(result)

    assert set(counts) == {
        "places",
        "transitions",
        "visible_transitions",
        "silent_transitions",
        "arcs",
    }
    assert counts["places"] == len(result.net.places)
    assert counts["transitions"] == len(result.net.transitions)
    assert counts["visible_transitions"] + counts["silent_transitions"] == counts["transitions"]
    assert counts["arcs"] == len(result.net.arcs)
    assert counts["places"] > 0 and counts["transitions"] > 0 and counts["arcs"] > 0


def test_format_marking_is_sorted_and_readable(prepared_basic):
    result = run_alpha(prepared_basic)

    text = format_marking(result.im)

    assert text
    assert "=" in text
    assert text == format_marking(dict(result.im))


def test_format_marking_empty():
    assert format_marking({}) == "kosong"
    assert format_marking(None) == "kosong"


def test_format_marking_sorts_names():
    class Place:
        def __init__(self, name):
            self.name = name

    assert format_marking({Place("z"): 1, Place("a"): 2}) == "a=2, z=1"
