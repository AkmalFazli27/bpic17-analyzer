CASE_ID = "case:concept:name"
ACTIVITY = "concept:name"
TIMESTAMP = "time:timestamp"
LIFECYCLE = "lifecycle:transition"
RESOURCE = "org:resource"
ORDER = "_order"

REQUIRED_COLUMNS = [CASE_ID, ACTIVITY, TIMESTAMP]
OPTIONAL_COLUMNS = [LIFECYCLE, RESOURCE]

ACT_O_ACCEPTED = "O_Accepted"
ACT_O_REFUSED = "O_Refused"
ACT_O_CANCELLED = "O_Cancelled"
ACT_W_FRAUD = "W_Assess Potential Fraud"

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
