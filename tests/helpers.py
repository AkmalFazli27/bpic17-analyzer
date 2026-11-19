from __future__ import annotations

import pandas as pd

from bpic17.config import ACTIVITY, CASE_ID, LIFECYCLE, ORDER, RESOURCE, TIMESTAMP


def make_log(events: list[dict]) -> pd.DataFrame:
    # Buat DataFrame log sintetis dengan skema kontrak.
    rows = []
    for index, event in enumerate(events):
        rows.append(
            {
                CASE_ID: event["case"],
                ACTIVITY: event["activity"],
                TIMESTAMP: pd.Timestamp(event["timestamp"]),
                LIFECYCLE: event.get("lifecycle", "complete"),
                RESOURCE: event.get("resource"),
                ORDER: index,
            }
        )
    df = pd.DataFrame(rows)
    if df.empty:
        return df
    return (
        df.sort_values([CASE_ID, TIMESTAMP, ORDER])
        .reset_index(drop=True)
    )
