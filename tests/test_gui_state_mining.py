from __future__ import annotations

import pandas as pd
import pytest

pytest.importorskip("PySide6")

from bpic17.filters.attribute_filter import AttributeFilter
from bpic17.gui.state import AppState
from bpic17.mining.preprocess import prepare_log
from bpic17.models import LogInfo, ModelResult, PreparedLog


def _log_info() -> LogInfo:
    return LogInfo(
        file_name="sample.xes",
        status="valid",
        n_cases=2,
        n_events=3,
        attributes=["case:concept:name"],
    )


def _prepared(basic_log) -> PreparedLog:
    return prepare_log(basic_log)


def _model(prepared: PreparedLog, algorithm: str = "alpha") -> ModelResult:
    return ModelResult(
        algorithm=algorithm,
        params={},
        net=object(),
        im={object(): 1},
        fm={object(): 1},
        n_cases=prepared.n_cases,
        n_events=prepared.n_events,
        discovery_seconds=0.01,
        pm4py_version="test",
        data_signature=prepared.signature,
    )


def test_initial_mining_state(qt_app):
    state = AppState()

    assert state.data_generation == 0
    assert state.prepared_log is None
    assert state.model_results == {}
    assert state.column_mapping is None
    assert state.model_result_for("alpha") is None


def test_set_prepared_log_accepts_current_generation(qt_app, basic_log):
    state = AppState()
    state.set_dataset(basic_log, _log_info())
    prepared = _prepared(basic_log)

    assert state.set_prepared_log(
        prepared, generation=state.data_generation
    ) is True
    assert state.prepared_log is prepared


def test_set_prepared_log_requires_generation(qt_app, basic_log):
    state = AppState()
    state.set_dataset(basic_log, _log_info())

    with pytest.raises(TypeError):
        state.set_prepared_log(_prepared(basic_log))


def test_late_prepared_log_after_filter_is_rejected(qt_app, basic_log):
    state = AppState()
    state.set_dataset(basic_log, _log_info())
    stale_prepared = _prepared(basic_log)
    stale_generation = state.data_generation
    state.set_prepared_log(stale_prepared, generation=stale_generation)
    state.set_model_result(_model(stale_prepared))

    state.apply_filters()

    assert state.set_prepared_log(
        stale_prepared, generation=stale_generation
    ) is False
    assert state.prepared_log is None
    assert state.model_results == {}


def test_new_prepared_signature_clears_old_models(qt_app, basic_log):
    state = AppState()
    state.set_dataset(basic_log, _log_info())
    first = _prepared(basic_log)
    state.set_prepared_log(first, generation=state.data_generation)
    state.set_model_result(_model(first))

    second = _prepared(basic_log.iloc[:-1].copy())
    assert state.set_prepared_log(
        second, generation=state.data_generation
    ) is True

    assert state.model_results == {}


def test_set_prepared_log_rejects_stale_generation(qt_app, basic_log):
    state = AppState()
    state.set_dataset(basic_log, _log_info())
    prepared = _prepared(basic_log)
    stale_generation = state.data_generation

    state.apply_filters()

    assert state.data_generation != stale_generation
    assert state.set_prepared_log(prepared, generation=stale_generation) is False
    assert state.prepared_log is None


def test_set_model_result_accepts_matching_signature(qt_app, basic_log):
    state = AppState()
    state.set_dataset(basic_log, _log_info())
    prepared = _prepared(basic_log)
    state.set_prepared_log(prepared, generation=state.data_generation)

    assert state.set_model_result(_model(prepared)) is True
    assert state.model_result_for("alpha") is not None
    assert state.model_results["alpha"].data_signature == prepared.signature


def test_set_model_result_rejects_stale_generation(qt_app, basic_log):
    state = AppState()
    state.set_dataset(basic_log, _log_info())
    prepared = _prepared(basic_log)
    state.set_prepared_log(prepared, generation=state.data_generation)
    model = _model(prepared)
    stale_generation = state.data_generation

    state.apply_filters()

    assert state.set_model_result(model, generation=stale_generation) is False
    assert state.model_results == {}


def test_set_model_result_rejects_signature_mismatch(qt_app, basic_log):
    state = AppState()
    state.set_dataset(basic_log, _log_info())
    state.set_prepared_log(_prepared(basic_log), generation=state.data_generation)
    other = prepare_log(basic_log.iloc[:-1].copy())

    assert state.set_model_result(_model(other)) is False
    assert state.model_results == {}


def test_set_model_result_requires_prepared(qt_app, basic_log):
    state = AppState()
    state.set_dataset(basic_log, _log_info())

    assert state.set_model_result(_model(_prepared(basic_log))) is False


def test_filter_change_clears_models_and_bumps_generation(qt_app, basic_log):
    state = AppState()
    state.set_dataset(basic_log, _log_info())
    prepared = _prepared(basic_log)
    state.set_prepared_log(prepared, generation=state.data_generation)
    state.set_model_result(_model(prepared))
    generation = state.data_generation

    state.apply_filters()

    assert state.data_generation == generation + 1
    assert state.prepared_log is None
    assert state.model_results == {}


def test_reset_filters_invalidates_models(qt_app, basic_log):
    state = AppState()
    state.set_dataset(basic_log, _log_info())
    prepared = _prepared(basic_log)
    state.set_prepared_log(prepared, generation=state.data_generation)
    state.set_model_result(_model(prepared))

    state.reset_filters()

    assert state.prepared_log is None
    assert state.model_results == {}
    assert state.data_generation > 0


def test_new_dataset_invalidates_models(qt_app, basic_log):
    state = AppState()
    state.set_dataset(basic_log, _log_info())
    prepared = _prepared(basic_log)
    state.set_prepared_log(prepared, generation=state.data_generation)
    state.set_model_result(_model(prepared))

    state.set_dataset(basic_log.copy(), _log_info())

    assert state.prepared_log is None
    assert state.model_results == {}


def test_clear_dataset_invalidates_models(qt_app, basic_log):
    state = AppState()
    state.set_dataset(basic_log, _log_info())
    prepared = _prepared(basic_log)
    state.set_prepared_log(prepared, generation=state.data_generation)
    state.set_model_result(_model(prepared))

    state.clear_dataset()

    assert state.prepared_log is None
    assert state.model_results == {}


def test_set_column_mapping_invalidates_models(qt_app, basic_log):
    state = AppState()
    state.set_dataset(basic_log, _log_info())
    prepared = _prepared(basic_log)
    state.set_prepared_log(prepared, generation=state.data_generation)
    state.set_model_result(_model(prepared))
    generation = state.data_generation

    state.set_column_mapping(
        {"case_id": "case:concept:name", "activity": "concept:name"}
    )

    assert state.column_mapping == {
        "case_id": "case:concept:name",
        "activity": "concept:name",
    }
    assert state.data_generation == generation + 1
    assert state.prepared_log is None
    assert state.model_results == {}


def test_clear_models_keeps_prepared_and_generation(qt_app, basic_log):
    state = AppState()
    state.set_dataset(basic_log, _log_info())
    prepared = _prepared(basic_log)
    state.set_prepared_log(prepared, generation=state.data_generation)
    state.set_model_result(_model(prepared))
    generation = state.data_generation

    state.clear_models()

    assert state.prepared_log is prepared
    assert state.model_results == {}
    assert state.data_generation == generation


def test_models_changed_signal_payload(qt_app, basic_log):
    state = AppState()
    state.set_dataset(basic_log, _log_info())
    prepared = _prepared(basic_log)
    state.set_prepared_log(prepared, generation=state.data_generation)
    payloads: list[str] = []
    state.models_changed.connect(payloads.append)

    state.set_model_result(_model(prepared))
    state.clear_models()

    assert payloads == ["alpha", ""]


def test_prepared_changed_signal(qt_app, basic_log):
    state = AppState()
    state.set_dataset(basic_log, _log_info())
    calls: list[bool] = []
    state.prepared_changed.connect(lambda: calls.append(True))

    state.set_prepared_log(_prepared(basic_log), generation=state.data_generation)

    assert calls == [True]


def test_model_results_survive_unrelated_dataset_status(qt_app, basic_log):
    from bpic17.gui.state import DatasetStatus

    state = AppState()
    state.set_dataset(basic_log, _log_info())
    prepared = _prepared(basic_log)
    state.set_prepared_log(prepared, generation=state.data_generation)
    state.set_model_result(_model(prepared))

    state.set_dataset_status(DatasetStatus.READY, "siap")

    assert state.prepared_log is prepared
    assert state.model_results


def test_stale_alpha_does_not_erase_fresh_inductive(qt_app, basic_log):
    state = AppState()
    state.set_dataset(basic_log, _log_info())
    prepared = _prepared(basic_log)
    state.set_prepared_log(prepared, generation=state.data_generation)
    state.set_model_result(_model(prepared, "alpha"))
    state.set_model_result(_model(prepared, "inductive"))
    stale_generation = state.data_generation

    state.apply_filters()
    state.set_prepared_log(_prepared(basic_log), generation=stale_generation)

    assert state.set_model_result(
        _model(prepared, "alpha"), generation=stale_generation
    ) is False
    assert state.model_results == {}
