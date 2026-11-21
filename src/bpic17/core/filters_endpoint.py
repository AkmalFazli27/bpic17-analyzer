from __future__ import annotations

import pandas as pd

from bpic17 import config


def filter_endpoint(df: pd.DataFrame, activity: str) -> list[str]:
    """Kembalikan Case ID yang event terakhirnya adalah ``activity``.

    Event diurutkan dengan ``(case:concept:name, time:timestamp, _order)``.
    ``_order`` menjamin urutan stabil ketika dua event memiliki timestamp yang
    sama. Jika kolom ``_order`` tidak tersedia, urutan baris asli dipakai
    sebagai fallback. Fungsi ini tidak mengubah DataFrame masukan dan tidak
    membuang event dari trace asli.
    """
    if df.empty:
        return []

    work = df.copy()
    if config.ORDER not in work.columns:
        work[config.ORDER] = range(len(work))

    work = work.sort_values(
        [config.CASE_ID, config.TIMESTAMP, config.ORDER],
        kind="mergesort",
    )
    last_events = work.groupby(config.CASE_ID, sort=False).tail(1)

    target = activity.strip().casefold()
    activities = (
        last_events[config.ACTIVITY]
        .astype("string")
        .str.strip()
        .str.casefold()
    )
    mask = activities.eq(target).fillna(False)

    return (
        last_events.loc[mask, config.CASE_ID]
        .dropna()
        .unique()
        .tolist()
    )
