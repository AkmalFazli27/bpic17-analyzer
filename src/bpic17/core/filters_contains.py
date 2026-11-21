from __future__ import annotations

import pandas as pd

from bpic17 import config


def filter_contains(df: pd.DataFrame, activity: str) -> list[str]:
    """Kembalikan Case ID unik yang memiliki minimal satu event ``activity``.

    Nama aktivitas pada log dan parameter dibersihkan dari whitespace di awal
    dan akhir sebelum dibandingkan secara tepat (case-sensitive). Fungsi ini
    hanya membaca DataFrame; event tidak dihapus dan DataFrame asli tidak
    diubah.

    Case ID dikembalikan sesuai urutan kemunculan pertamanya di ``df``.
    """
    if df.empty:
        return []

    target = activity.strip()
    activities = df[config.ACTIVITY].astype("string").str.strip()
    mask = activities.eq(target).fillna(False)

    return df.loc[mask, config.CASE_ID].dropna().unique().tolist()
