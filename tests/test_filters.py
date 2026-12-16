"""Unit tests for the general-purpose filter engine and individual filter classes."""
from __future__ import annotations

import pandas as pd
import pytest

from bpic17 import config
from bpic17.filters import (
    AttributeFilter,
    EndpointsFilter,
    FilterEngine,
    FollowerFilter,
    PerformanceFilter,
    TimeframeFilter,
    VariationFilter,
    extract_variants,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


def _make_df() -> pd.DataFrame:
    """Minimal synthetic event log with 3 cases and 7 events.

    Timestamps are naive (no timezone), matching what make_log produces,
    so comparisons with TimeframeFilter are consistent.
    """
    rows = [
        # Case A: W_Call -> O_Accepted -> W_Complete
        {config.CASE_ID: "A", config.ACTIVITY: "W_Call",    config.TIMESTAMP: "2020-01-01", config.ORDER: 0},
        {config.CASE_ID: "A", config.ACTIVITY: "O_Accepted", config.TIMESTAMP: "2020-01-02", config.ORDER: 1},
        {config.CASE_ID: "A", config.ACTIVITY: "W_Complete", config.TIMESTAMP: "2020-01-05", config.ORDER: 2},
        # Case B: W_Call -> O_Refused
        {config.CASE_ID: "B", config.ACTIVITY: "W_Call",    config.TIMESTAMP: "2020-01-03", config.ORDER: 3},
        {config.CASE_ID: "B", config.ACTIVITY: "O_Refused",  config.TIMESTAMP: "2020-01-04", config.ORDER: 4},
        # Case C: O_Accepted -> W_Complete
        {config.CASE_ID: "C", config.ACTIVITY: "O_Accepted", config.TIMESTAMP: "2020-02-01", config.ORDER: 5},
        {config.CASE_ID: "C", config.ACTIVITY: "W_Complete", config.TIMESTAMP: "2020-02-05", config.ORDER: 6},
    ]
    df = pd.DataFrame(rows)
    df[config.TIMESTAMP] = pd.to_datetime(df[config.TIMESTAMP])
    return df.reset_index(drop=True)


@pytest.fixture()
def df():
    return _make_df()


# ---------------------------------------------------------------------------
# AttributeFilter
# ---------------------------------------------------------------------------


class TestAttributeFilter:
    def test_equals_case_mode(self, df):
        f = AttributeFilter(config.ACTIVITY, "equals", "O_Accepted", mode="case")
        result = f.apply(df)
        cases = result[config.CASE_ID].unique().tolist()
        assert set(cases) == {"A", "C"}
        # All events of matching cases are preserved
        assert len(result[result[config.CASE_ID] == "A"]) == 3
        assert len(result[result[config.CASE_ID] == "C"]) == 2

    def test_equals_event_mode(self, df):
        f = AttributeFilter(config.ACTIVITY, "equals", "O_Accepted", mode="event")
        result = f.apply(df)
        assert all(result[config.ACTIVITY].str.casefold() == "o_accepted")
        assert len(result) == 2

    def test_not_equals_case_mode(self, df):
        # Case-mode not_equals: keep all cases that have at least one event where activity != O_Accepted.
        # All 3 cases have other events too, so all are kept.
        f = AttributeFilter(config.ACTIVITY, "not_equals", "O_Accepted", mode="case")
        result = f.apply(df)
        cases = set(result[config.CASE_ID].unique())
        # B has W_Call and O_Refused (no O_Accepted at all) → kept
        assert "B" in cases
        # A has W_Call and W_Complete (not O_Accepted) → kept
        assert "A" in cases
        # C has W_Complete (not O_Accepted) → kept
        assert "C" in cases

    def test_not_equals_event_mode(self, df):
        # Event-mode not_equals: keep only events where activity != O_Accepted.
        f = AttributeFilter(config.ACTIVITY, "not_equals", "O_Accepted", mode="event")
        result = f.apply(df)
        assert "O_Accepted" not in result[config.ACTIVITY].values
        assert len(result) == len(df) - 2  # 2 O_Accepted events removed

    def test_contains_case_mode(self, df):
        f = AttributeFilter(config.ACTIVITY, "contains", "W_", mode="case")
        result = f.apply(df)
        cases = set(result[config.CASE_ID].unique())
        assert "A" in cases  # has W_Call and W_Complete
        assert "B" in cases  # has W_Call
        assert "C" in cases  # has W_Complete

    def test_case_insensitive(self, df):
        f = AttributeFilter(config.ACTIVITY, "equals", "o_ACCEPTED", mode="case")
        result = f.apply(df)
        assert set(result[config.CASE_ID].unique()) == {"A", "C"}

    def test_missing_attribute_returns_copy(self, df):
        f = AttributeFilter("nonexistent_col", "equals", "X")
        result = f.apply(df)
        assert len(result) == len(df)

    def test_empty_df(self):
        f = AttributeFilter(config.ACTIVITY, "equals", "X")
        result = f.apply(pd.DataFrame())
        assert result.empty

    def test_description_format(self):
        f = AttributeFilter("concept:name", "equals", "O_Accepted", mode="case")
        assert "O_Accepted" in f.description
        assert "==" in f.description

    def test_to_dict_round_trip(self):
        f = AttributeFilter("col", "contains", "val", mode="event", filter_id="test-id")
        d = f.to_dict()
        assert d["attribute"] == "col"
        assert d["operator"] == "contains"
        assert d["value"] == "val"
        assert d["value_max"] is None
        assert d["mode"] == "event"
        assert d["id"] == "test-id"

    def test_starts_with_event_and_case_mode(self, df):
        f_evt = AttributeFilter(config.ACTIVITY, "starts_with", "o_", mode="event")
        res_evt = f_evt.apply(df)
        assert set(res_evt[config.ACTIVITY].unique()) == {"O_Accepted", "O_Refused"}

        f_case = AttributeFilter(config.ACTIVITY, "starts_with", "o_acc", mode="case")
        res_case = f_case.apply(df)
        assert set(res_case[config.CASE_ID].unique()) == {"A", "C"}

    def test_between_inclusive_numeric(self):
        num_df = pd.DataFrame(
            {
                config.CASE_ID: ["C1", "C1", "C2", "C3", "C4"],
                config.ACTIVITY: ["A", "B", "A", "A", "A"],
                "case:AMOUNT_REQ": [10000, 10000, 15000.5, 20000, 9999.99],
            }
        )
        f = AttributeFilter("case:AMOUNT_REQ", "between", "10000", mode="case", value_max="20000")
        res = f.apply(num_df)
        assert set(res[config.CASE_ID].unique()) == {"C1", "C2", "C3"}

    def test_between_validation_errors(self):
        with pytest.raises(ValueError, match="maksimum"):
            AttributeFilter("case:AMOUNT_REQ", "between", "10000")
        with pytest.raises(ValueError, match="angka"):
            AttributeFilter("case:AMOUNT_REQ", "between", "abc", value_max="20000")
        with pytest.raises(ValueError, match="lebih besar"):
            AttributeFilter("case:AMOUNT_REQ", "between", "25000", value_max="20000")

    def test_exclude_case_mode(self, df):
        # Case A & C contain O_Accepted; only Case B does not.
        f = AttributeFilter(config.ACTIVITY, "equals", "O_Accepted", mode="exclude_case")
        res = f.apply(df)
        assert set(res[config.CASE_ID].unique()) == {"B"}
        assert len(res) == 2


# ---------------------------------------------------------------------------
# TimeframeFilter
# ---------------------------------------------------------------------------


class TestTimeframeFilter:
    def test_intersecting_mode(self, df):
        f = TimeframeFilter(start_date="2020-01-01", end_date="2020-01-31", mode="intersecting")
        result = f.apply(df)
        cases = set(result[config.CASE_ID].unique())
        # A and B fall in January; C falls in February
        assert "A" in cases
        assert "B" in cases
        assert "C" not in cases

    def test_trim_mode(self, df):
        # Only events Jan 2 00:00 UTC through Jan 4 23:59 UTC (use end of day)
        f = TimeframeFilter(start_date="2020-01-02 00:00", end_date="2020-01-04 23:59", mode="trim")
        result = f.apply(df)
        activities = result[config.ACTIVITY].tolist()
        # A's O_Accepted (Jan 2 09:00) and B's W_Call (Jan 3) + O_Refused (Jan 4 09:00) are in range
        assert "O_Accepted" in activities   # A: Jan 2 09:00
        assert "O_Refused" in activities    # B: Jan 4 09:00
        assert "W_Complete" not in activities  # Jan 5 10:00 → outside
        # A's W_Call (Jan 1) is outside; B's W_Call (Jan 3) is inside
        assert "B" in result[config.CASE_ID].values

    def test_complete_mode(self, df):
        # Complete mode: all events of a case must fall within the range
        # Range: Jan 2 00:00 – Jan 5 23:59 UTC
        # Case A: Jan 1 (outside!) → excluded
        # Case B: Jan 3 + Jan 4 → both inside → kept
        # Case C: Feb 1 + Feb 5 → outside → excluded
        f = TimeframeFilter(start_date="2020-01-02 00:00", end_date="2020-01-05 23:59", mode="complete")
        result = f.apply(df)
        cases = set(result[config.CASE_ID].unique())
        # Case B: Jan 3 (W_Call) and Jan 4 (O_Refused) — both in range
        assert "B" in cases
        # Case A starts Jan 1 → outside range → excluded
        assert "A" not in cases
        # Case C is February → excluded
        assert "C" not in cases

    def test_start_date_only(self, df):
        f = TimeframeFilter(start_date="2020-02-01", mode="intersecting")
        result = f.apply(df)
        cases = set(result[config.CASE_ID].unique())
        assert "C" in cases
        # A and B have no events in Feb
        assert "A" not in cases
        assert "B" not in cases

    def test_invalid_date_range_raises(self):
        with pytest.raises(ValueError, match="tanggal"):
            TimeframeFilter(start_date="2020-12-31", end_date="2020-01-01")

    def test_empty_df(self):
        f = TimeframeFilter(start_date="2020-01-01", end_date="2020-12-31")
        result = f.apply(pd.DataFrame())
        assert result.empty

    def test_started_in_mode_retains_later_events(self, df):
        # Case A starts Jan 1 (ends Jan 5), B starts Jan 3, C starts Feb 1
        # With started_in [2020-01-01, 2020-01-02], only Case A qualifies and keeps Jan 5 event
        f = TimeframeFilter(
            start_date="2020-01-01 00:00:00",
            end_date="2020-01-02 23:59:59",
            mode="started_in",
        )
        result = f.apply(df)
        assert set(result[config.CASE_ID].unique()) == {"A"}
        assert len(result) == 3

    def test_started_in_preserves_original_xes_timezone(self, tmp_path):
        from bpic17.core.loader import load_xes

        xes_path = tmp_path / "tz_sample.xes"
        xes_path.write_text(
            """<?xml version="1.0" encoding="UTF-8"?>
<log xes.version="1.0" xmlns="http://www.xes-standard.org/">
  <trace>
    <string key="concept:name" value="C_NOV"/>
    <event>
      <string key="concept:name" value="A_SUBMITTED"/>
      <date key="time:timestamp" value="2011-11-01T00:15:00.000+01:00"/>
    </event>
    <event>
      <string key="concept:name" value="A_FINALIZED"/>
      <date key="time:timestamp" value="2011-12-05T10:00:00.000+01:00"/>
    </event>
  </trace>
  <trace>
    <string key="concept:name" value="C_OCT"/>
    <event>
      <string key="concept:name" value="A_SUBMITTED"/>
      <date key="time:timestamp" value="2011-10-31T23:45:00.000+01:00"/>
    </event>
  </trace>
</log>""",
            encoding="utf-8",
        )
        loaded_df, _ = load_xes(str(xes_path))
        assert config.ORIGINAL_TIMESTAMP in loaded_df.columns

        f = TimeframeFilter(
            start_date="2011-11-01 00:00:00",
            end_date="2011-11-30 23:59:59",
            mode="started_in",
        )
        res = f.apply(loaded_df)
        assert set(res[config.CASE_ID].unique()) == {"C_NOV"}
        assert len(res) == 2


# ---------------------------------------------------------------------------
# PerformanceFilter
# ---------------------------------------------------------------------------


class TestPerformanceFilter:
    def test_min_duration(self, df):
        # Case A: 4 days (Jan 1–5); Case B: 1 day (Jan 3–4)
        f = PerformanceFilter(min_duration_days=3.0)
        result = f.apply(df)
        cases = set(result[config.CASE_ID].unique())
        assert "A" in cases
        assert "B" not in cases

    def test_max_duration(self, df):
        f = PerformanceFilter(max_duration_days=2.0)
        result = f.apply(df)
        cases = set(result[config.CASE_ID].unique())
        assert "B" in cases
        assert "A" not in cases

    def test_min_events(self, df):
        # A has 3 events, B has 2, C has 2
        f = PerformanceFilter(min_events=3)
        result = f.apply(df)
        cases = set(result[config.CASE_ID].unique())
        assert "A" in cases
        assert "B" not in cases
        assert "C" not in cases

    def test_max_events(self, df):
        f = PerformanceFilter(max_events=2)
        result = f.apply(df)
        cases = set(result[config.CASE_ID].unique())
        assert "A" not in cases
        assert "B" in cases
        assert "C" in cases

    def test_invalid_duration_raises(self):
        with pytest.raises(ValueError):
            PerformanceFilter(min_duration_days=5.0, max_duration_days=1.0)

    def test_invalid_event_count_raises(self):
        with pytest.raises(ValueError):
            PerformanceFilter(min_events=10, max_events=2)

    def test_empty_df(self):
        f = PerformanceFilter(min_duration_days=1.0)
        result = f.apply(pd.DataFrame())
        assert result.empty


# ---------------------------------------------------------------------------
# EndpointsFilter
# ---------------------------------------------------------------------------


class TestEndpointsFilter:
    def test_start_activity(self, df):
        f = EndpointsFilter(start_activity="W_Call")
        result = f.apply(df)
        cases = set(result[config.CASE_ID].unique())
        assert "A" in cases
        assert "B" in cases
        assert "C" not in cases  # starts with O_Accepted

    def test_end_activity(self, df):
        f = EndpointsFilter(end_activity="W_Complete")
        result = f.apply(df)
        cases = set(result[config.CASE_ID].unique())
        assert "A" in cases
        assert "C" in cases
        assert "B" not in cases  # ends with O_Refused

    def test_both_start_and_end(self, df):
        f = EndpointsFilter(start_activity="W_Call", end_activity="W_Complete")
        result = f.apply(df)
        cases = set(result[config.CASE_ID].unique())
        assert "A" in cases
        assert "B" not in cases  # ends with O_Refused
        assert "C" not in cases  # starts with O_Accepted

    def test_case_insensitive(self, df):
        f = EndpointsFilter(start_activity="w_call")
        result = f.apply(df)
        assert "A" in result[config.CASE_ID].values

    def test_no_endpoints_returns_all(self, df):
        f = EndpointsFilter()
        result = f.apply(df)
        assert len(result) == len(df)

    def test_empty_df(self):
        f = EndpointsFilter(start_activity="X")
        result = f.apply(pd.DataFrame())
        assert result.empty


# ---------------------------------------------------------------------------
# FollowerFilter
# ---------------------------------------------------------------------------


class TestFollowerFilter:
    def test_directly_follows(self, df):
        f = FollowerFilter(activity_a="W_Call", activity_b="O_Accepted", relation="directly_follows", mode="include")
        result = f.apply(df)
        cases = set(result[config.CASE_ID].unique())
        # Only case A has W_Call directly followed by O_Accepted
        assert "A" in cases
        # Case B: W_Call → O_Refused (not O_Accepted)
        assert "B" not in cases
        # Case C starts with O_Accepted (no W_Call)
        assert "C" not in cases

    def test_eventually_follows(self, df):
        f = FollowerFilter(activity_a="O_Accepted", activity_b="W_Complete", relation="eventually_follows", mode="include")
        result = f.apply(df)
        cases = set(result[config.CASE_ID].unique())
        assert "A" in cases
        assert "C" in cases
        assert "B" not in cases

    def test_exclude_mode(self, df):
        # Exclude cases where W_Call directly followed by O_Accepted
        f = FollowerFilter(activity_a="W_Call", activity_b="O_Accepted", relation="directly_follows", mode="exclude")
        result = f.apply(df)
        cases = set(result[config.CASE_ID].unique())
        # Case A has the relationship → excluded
        assert "A" not in cases
        # Case B has W_Call → O_Refused, doesn't match → kept
        assert "B" in cases

    def test_empty_df(self):
        f = FollowerFilter(activity_a="A", activity_b="B", relation="directly_follows", mode="include")
        result = f.apply(pd.DataFrame())
        assert result.empty


# ---------------------------------------------------------------------------
# VariationFilter + extract_variants
# ---------------------------------------------------------------------------


class TestVariationFilter:
    def test_extract_variants(self, df):
        _case_to_variant, variants = extract_variants(df)
        assert len(variants) > 0
        # Each VariantInfo should have a non-empty activities tuple
        for v in variants:
            assert len(v.activities) > 0
            assert v.case_count >= 1

    def test_extract_variants_returns_mapping(self, df):
        case_to_variant, variants = extract_variants(df)
        # Mapping should cover all cases
        assert set(case_to_variant.keys()) == {"A", "B", "C"}
        # All variant ids should be in range [1, len(variants)]
        for v_id in case_to_variant.values():
            assert 1 <= v_id <= len(variants)

    def test_variation_filter_top_variant(self, df):
        case_to_variant, variants = extract_variants(df)
        # Keep only cases belonging to variant #1 (most common)
        f = VariationFilter(selected_variant_ids=[1], mode="include")
        result = f.apply(df)
        assert len(result) > 0
        # Every retained case must map to variant_id=1
        result_cases = set(result[config.CASE_ID].unique())
        for c_id in result_cases:
            assert case_to_variant[c_id] == 1

    def test_variation_filter_no_ids_returns_all(self, df):
        f = VariationFilter(selected_variant_ids=[], mode="include")
        result = f.apply(df)
        assert len(result) == len(df)

    def test_variation_filter_exclude_mode(self, df):
        case_to_variant, variants = extract_variants(df)
        # Exclude variant #1 → should keep all OTHER cases
        f = VariationFilter(selected_variant_ids=[1], mode="exclude")
        result = f.apply(df)
        result_cases = set(result[config.CASE_ID].unique())
        for c_id in result_cases:
            assert case_to_variant[c_id] != 1

    def test_empty_df(self):
        f = VariationFilter(selected_variant_ids=[1], mode="include")
        result = f.apply(pd.DataFrame())
        assert result.empty


# ---------------------------------------------------------------------------
# FilterEngine
# ---------------------------------------------------------------------------


class TestFilterEngine:
    def test_empty_engine_returns_copy(self, df):
        engine = FilterEngine()
        result = engine.apply(df)
        assert isinstance(result.filtered_df, pd.DataFrame)
        assert len(result.filtered_df) == len(df)
        assert result.final_cases == result.initial_cases
        assert len(result.step_summaries) == 0

    def test_single_filter(self, df):
        engine = FilterEngine()
        engine.add_filter(AttributeFilter(config.ACTIVITY, "equals", "O_Accepted", mode="case"))
        result = engine.apply(df)
        assert result.final_cases == 2  # A and C
        assert result.initial_cases == 3
        assert len(result.step_summaries) == 1

    def test_chained_and_filters(self, df):
        engine = FilterEngine()
        engine.add_filter(EndpointsFilter(start_activity="W_Call"))       # keeps A, B
        engine.add_filter(EndpointsFilter(end_activity="W_Complete"))     # keeps A (not B which ends in O_Refused)
        result = engine.apply(df)
        assert result.final_cases == 1
        assert result.filtered_df[config.CASE_ID].unique()[0] == "A"
        assert len(result.step_summaries) == 2

    def test_remove_filter_by_index(self, df):
        engine = FilterEngine()
        f1 = AttributeFilter(config.ACTIVITY, "equals", "O_Accepted", mode="case")
        f2 = EndpointsFilter(start_activity="W_Call")
        engine.add_filter(f1)
        engine.add_filter(f2)
        assert engine.remove_filter(0) is True
        assert len(engine.filters) == 1
        assert engine.filters[0] is f2

    def test_remove_filter_by_id(self, df):
        engine = FilterEngine()
        f = AttributeFilter(config.ACTIVITY, "equals", "X", filter_id="myid")
        engine.add_filter(f)
        assert engine.remove_filter("myid") is True
        assert len(engine.filters) == 0

    def test_remove_nonexistent_returns_false(self):
        engine = FilterEngine()
        assert engine.remove_filter("does-not-exist") is False
        assert engine.remove_filter(99) is False

    def test_clear_filters(self, df):
        engine = FilterEngine()
        engine.add_filter(AttributeFilter(config.ACTIVITY, "equals", "X"))
        engine.clear_filters()
        assert len(engine.filters) == 0
        result = engine.apply(df)
        assert result.final_cases == result.initial_cases

    def test_case_retention_pct(self, df):
        engine = FilterEngine()
        engine.add_filter(EndpointsFilter(start_activity="W_Call"))  # keeps A, B → 2 of 3 cases
        result = engine.apply(df)
        expected = round((2 / 3) * 100, 2)
        assert result.case_retention_pct == expected

    def test_event_retention_pct_zero_initial(self):
        engine = FilterEngine()
        empty = pd.DataFrame()
        result = engine.apply(empty)
        assert result.event_retention_pct == 0.0
        assert result.case_retention_pct == 0.0

    def test_initial_filters_constructor(self, df):
        f = EndpointsFilter(end_activity="W_Complete")
        engine = FilterEngine(filters=[f])
        assert len(engine.filters) == 1
        result = engine.apply(df)
        assert result.final_cases == 2  # A and C end with W_Complete

    def test_step_summaries_audit_trail(self, df):
        engine = FilterEngine()
        engine.add_filter(EndpointsFilter(start_activity="W_Call"))    # step 1: A,B
        engine.add_filter(EndpointsFilter(end_activity="W_Complete"))  # step 2: A only
        result = engine.apply(df)
        assert result.step_summaries[0].input_cases == 3
        assert result.step_summaries[0].output_cases == 2
        assert result.step_summaries[1].input_cases == 2
        assert result.step_summaries[1].output_cases == 1
