"""Satu-satunya pintu impor kontrak kualitas.

Bila dataclass sudah tersedia di ``bpic17.models`` (hasil pekerjaan Anggota 2),
modul ini otomatis memakainya. Jika belum, ia memakai salinan sementara di
``_contract_stub`` sehingga pengalihan nanti hanya perlu menghapus fallback.
"""

from __future__ import annotations

try:  # pragma: no cover - bergantung pada status merge Anggota 2
    from bpic17.models import (  # type: ignore[attr-defined]
        MetricValue,
        ModelResult,
        PreparedLog,
        QualityReport,
    )
except ImportError:  # pragma: no cover - kondisi saat ini
    from bpic17.mining._contract_stub import (
        MetricValue,
        ModelResult,
        PreparedLog,
        QualityReport,
    )

__all__ = [
    "MetricValue",
    "ModelResult",
    "PreparedLog",
    "QualityReport",
]
