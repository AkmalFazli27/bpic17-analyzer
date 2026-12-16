CASE_ID = "case:concept:name"
ACTIVITY = "concept:name"
TIMESTAMP = "time:timestamp"
LIFECYCLE = "lifecycle:transition"
RESOURCE = "org:resource"
ORDER = "_order"
ORIGINAL_TIMESTAMP = "_original_timestamp"

REQUIRED_COLUMNS = [CASE_ID, ACTIVITY, TIMESTAMP]
OPTIONAL_COLUMNS = [LIFECYCLE, RESOURCE]

LIFECYCLE_COMPLETE = "complete"

EVIDENCE_COLUMNS = [
    "case_id",
    "activity",
    "timestamp",
    "lifecycle",
    "resource",
    "position",
    "role",
]


def __getattr__(name: str) -> str:
    # Compatibility for the Stage 1 scripts and notebooks.
    if name in ("ACT_O_ACCEPTED", "ACT_O_REFUSED", "ACT_O_CANCELLED", "ACT_W_FRAUD"):
        from bpic17.analysis import bpic17_case_study

        return getattr(bpic17_case_study, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
