from __future__ import annotations

import warnings

import pandas as pd

from bpic17 import config
from bpic17.core.filters_contains import filter_contains
from bpic17.core.filters_endpoint import filter_endpoint

__all__ = ["get_complete_occurrences", "filter_contains", "filter_endpoint"]


def _normalized(series: pd.Series) -> pd.Series:
    """Rapikan spasi di tepi dan samakan huruf menjadi huruf kecil."""
    return series.astype("string").str.strip().str.casefold()


def get_complete_occurrences(df: pd.DataFrame, activity: str) -> pd.DataFrame:
    """Ambil kemunculan lengkap (``complete``) satu aktivitas dari event log.

    Event dianggap kemunculan aktivitas ``activity`` bila ``concept:name``
    sama setelah spasi di tepi dirapikan dan huruf besar/kecil diabaikan.
    Event hanya dikembalikan jika ``lifecycle:transition`` bernilai
    ``"complete"`` dengan normalisasi yang sama, sehingga ``schedule``,
    ``start``, ``ate_abort``, dan status lain tidak ikut terhitung.

    Hasil adalah salinan: seluruh kolom asli dipertahankan (termasuk
    ``_order`` bila ada) beserta indeks baris aslinya, dan DataFrame masukan
    tidak diubah. Urutan baris mengikuti urutan pada ``df``.

    Jika kolom ``lifecycle:transition`` tidak tersedia, fungsi tidak gagal:
    semua event aktivitas target dikembalikan dan ``UserWarning`` dikeluarkan
    karena hasilnya bisa berbeda dari definisi soal (complete-only). Log
    kosong mengembalikan salinan kosong tanpa peringatan, dan aktivitas yang
    tidak ditemukan mengembalikan DataFrame kosong dengan kolom yang sama.

    Parameters
    ----------
    df:
        DataFrame event log sesuai keluaran ``pm4py.convert_to_dataframe``.
    activity:
        Nama aktivitas target, misalnya ``"W_Assess Potential Fraud"``.

    Returns
    -------
    pandas.DataFrame
        Salinan baris yang cocok, dengan kolom asli tidak berubah.
    """
    if df.empty:
        return df.copy()

    target = str(activity).strip().casefold()
    activity_mask = _normalized(df[config.ACTIVITY]).eq(target).fillna(False)

    if config.LIFECYCLE not in df.columns:
        warnings.warn(
            f"Kolom {config.LIFECYCLE!r} tidak ditemukan; semua event "
            f"aktivitas {activity!r} dikembalikan tanpa penyaringan "
            "lifecycle, sehingga hasilnya mungkin berbeda dari definisi soal "
            "(complete-only).",
            UserWarning,
            stacklevel=2,
        )
    else:
        lifecycle_mask = (
            _normalized(df[config.LIFECYCLE])
            .eq(config.LIFECYCLE_COMPLETE.casefold())
            .fillna(False)
        )
        activity_mask &= lifecycle_mask

    return df.loc[activity_mask].copy()
