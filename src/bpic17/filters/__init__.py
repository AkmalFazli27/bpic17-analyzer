"""General-purpose process mining filter package for BPIC17 Analyzer."""
from __future__ import annotations

from bpic17.filters.base import BaseFilter, FilterSummary
from bpic17.filters.attribute_filter import AttributeFilter
from bpic17.filters.timeframe_filter import TimeframeFilter
from bpic17.filters.performance_filter import PerformanceFilter
from bpic17.filters.endpoint_filter import EndpointsFilter
from bpic17.filters.follower_filter import FollowerFilter
from bpic17.filters.variation_filter import VariationFilter, VariantInfo, extract_variants
from bpic17.filters.engine import FilterEngine, EngineResult

__all__ = [
    "BaseFilter",
    "FilterSummary",
    "AttributeFilter",
    "TimeframeFilter",
    "PerformanceFilter",
    "EndpointsFilter",
    "FollowerFilter",
    "VariationFilter",
    "VariantInfo",
    "extract_variants",
    "FilterEngine",
    "EngineResult",
]
