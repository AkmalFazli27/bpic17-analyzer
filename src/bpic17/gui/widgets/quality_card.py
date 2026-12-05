from __future__ import annotations

from typing import TYPE_CHECKING

from PySide6.QtWidgets import (
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QWidget,
)

from bpic17.gui.widgets.info_banner import InfoBanner
from bpic17.gui.widgets.section_card import SectionCard
from bpic17.gui.widgets.stat_card import StatCard

if TYPE_CHECKING:
    from bpic17.mining._contract import (
        MetricValue,
        ModelResult,
        QualityReport,
    )


_METRIC_INFO: dict[str, tuple[str, str, str]] = {
    "fitness": (
        "Fitness",
        "Seberapa banyak perilaku log yang dapat diputar ulang oleh model. "
        "Nilai mendekati 1 berarti hampir semua perilaku log cocok dengan model.",
        "pm4py.fitness_token_based_replay(log, net, im, fm)",
    ),
    "precision": (
        "Precision",
        "Seberapa tepat model hanya mengizinkan perilaku yang benar-benar "
        "terlihat di log. Nilai mendekati 1 berarti model tidak terlalu longgar.",
        "pm4py.precision_token_based_replay(log, net, im, fm)",
    ),
    "generalization": (
        "Generalization",
        "Seberapa baik model mampu menangani perilaku baru yang belum terlihat "
        "di log. Nilai mendekati 1 berarti model tidak terlalu menyalin log.",
        "pm4py.generalization_tbr(log, net, im, fm)",
    ),
    "simplicity": (
        "Simplicity",
        "Seberapa sederhana struktur Petri net. Nilai mendekati 1 berarti model "
        "lebih mudah dipahami dan tidak berbelit-belit.",
        "pm4py.simplicity_petri_net(net, im, fm)",
    ),
}

_SOUNDNESS_TOOLTIP = (
    "Soundness memeriksa apakah Petri net adalah workflow net yang sound: "
    "tidak deadlock, tidak livelock, dan selalu bisa mencapai final marking.\n"
    "PM4Py: pm4py.check_soundness(net, im, fm)"
)


def _repolish(widget: QWidget) -> None:
    style = widget.style()
    if style is not None:
        style.unpolish(widget)
        style.polish(widget)


def _format_metric_value(value: float | bool | None) -> str:
    if value is None:
        return "N/A"
    if isinstance(value, bool):
        return "Ya" if value else "Tidak"
    try:
        return f"{float(value):.3f}"
    except (TypeError, ValueError):
        return "N/A"


def _format_diagnostics(diagnostics: dict | None) -> str:
    if not diagnostics:
        return ""
    lines: list[str] = []
    for key, value in diagnostics.items():
        label = getattr(key, "value", key)
        text = " ".join(str(value).split())
        if len(text) > 800:
            text = f"{text[:797]}..."
        lines.append(f"{label}: {text}")
    joined = "\n".join(lines)
    if len(joined) > 6000:
        joined = f"{joined[:5997]}..."
    return joined


class QualityCard(SectionCard):
    """Card that presents soundness and the four PM4Py quality metrics."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(
            "Kualitas Model",
            "Soundness dan empat dimensi kualitas model menurut PM4Py.",
            parent,
        )
        self._report: QualityReport | None = None
        self._model: ModelResult | None = None
        self._busy = False

        self._build_body()

    def _build_body(self) -> None:
        header = QHBoxLayout()
        header.setContentsMargins(0, 0, 0, 0)
        header.setSpacing(8)

        soundness_label = QLabel("Soundness", self)
        soundness_label.setObjectName("statLabel")
        soundness_label.setToolTip(_SOUNDNESS_TOOLTIP)
        header.addWidget(soundness_label)

        self.soundness_badge = QLabel("N/A", self)
        self.soundness_badge.setObjectName("membershipBadge")
        self.soundness_badge.setProperty("state", "pending")
        self.soundness_badge.setToolTip(_SOUNDNESS_TOOLTIP)
        header.addWidget(self.soundness_badge)
        header.addStretch(1)
        self.add_layout(header)

        self.soundness_reason = QLabel("", self)
        self.soundness_reason.setObjectName("captionText")
        self.soundness_reason.setWordWrap(True)
        self.soundness_reason.setVisible(False)
        self.add_widget(self.soundness_reason)

        self.busy_label = QLabel("", self)
        self.busy_label.setObjectName("captionText")
        self.busy_label.setWordWrap(True)
        self.busy_label.setVisible(False)
        self.add_widget(self.busy_label)

        self.busy_bar = QProgressBar(self)
        self.busy_bar.setRange(0, 0)
        self.busy_bar.setFixedHeight(6)
        self.busy_bar.setVisible(False)
        self.add_widget(self.busy_bar)

        grid = QGridLayout()
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(10)

        self.metric_cards: dict[str, StatCard] = {}
        for index, key in enumerate(
            ("fitness", "precision", "generalization", "simplicity")
        ):
            label, definition, function = _METRIC_INFO[key]
            tooltip = f"{definition}\nPM4Py: {function}"
            card = StatCard(label, "N/A", compact=True, parent=self)
            card.setToolTip(tooltip)
            card.label_label.setToolTip(tooltip)
            card.value_label.setToolTip(tooltip)
            card.subtitle_label.setToolTip(tooltip)
            self.metric_cards[key] = card
            grid.addWidget(card, index // 2, index % 2)

        self.fitness_card = self.metric_cards["fitness"]
        self.precision_card = self.metric_cards["precision"]
        self.generalization_card = self.metric_cards["generalization"]
        self.simplicity_card = self.metric_cards["simplicity"]
        self.add_layout(grid)

        self.meta_label = QLabel("-", self)
        self.meta_label.setObjectName("captionText")
        self.meta_label.setWordWrap(True)
        self.add_widget(self.meta_label)

        self.diagnostics_banner = InfoBanner("info", "", "", self)
        self.diagnostics_banner.setVisible(False)
        self.add_widget(self.diagnostics_banner)

    @property
    def report(self) -> QualityReport | None:
        return self._report

    @property
    def is_busy(self) -> bool:
        return self._busy

    def set_report(
        self,
        report: QualityReport | None,
        model: ModelResult | None = None,
    ) -> None:
        self._report = report
        self._model = model
        if report is None:
            self.clear()
            return

        self._set_soundness(report.soundness)
        for key, card in self.metric_cards.items():
            self._set_metric(card, getattr(report, key))
        self._set_meta(model)

        details = _format_diagnostics(report.diagnostics)
        if details:
            self.diagnostics_banner.set_message(
                "Diagnostik soundness tersedia. Klik Detail untuk melihat rincian.",
                details,
            )
            self.diagnostics_banner.setVisible(True)
        else:
            self.diagnostics_banner.clear()

        self.set_busy(False)

    def _set_soundness(self, metric: MetricValue | None) -> None:
        if metric is not None and metric.status == "ok":
            if metric.value is True:
                text, state = "Sound", "pass"
            elif metric.value is False:
                text, state = "Not Sound", "fail"
            else:
                text, state = "N/A", "pending"
        else:
            text, state = "N/A", "pending"

        self.soundness_badge.setText(text)
        self.soundness_badge.setProperty("state", state)
        _repolish(self.soundness_badge)

        reason = metric.reason if metric is not None and metric.status == "na" else None
        self.soundness_reason.setText(reason or "")
        self.soundness_reason.setVisible(bool(reason))

    def _set_metric(self, card: StatCard, metric: MetricValue | None) -> None:
        if metric is None or metric.status == "na" or metric.value is None:
            card.set_value("N/A")
            card.value_label.setProperty("role", "muted")
            reason = (
                metric.reason
                if metric is not None and metric.reason
                else "Nilai tidak tersedia."
            )
            card.set_subtitle(reason)
        else:
            card.set_value(_format_metric_value(metric.value))
            card.value_label.setProperty("role", "")
            card.set_subtitle("")
        card.set_accent(False)
        _repolish(card.value_label)

    def _set_meta(self, model: ModelResult | None) -> None:
        if model is None:
            self.meta_label.setText("-")
            return

        parts: list[str] = []
        algorithm = getattr(model, "algorithm", None)
        if algorithm:
            parts.append(f"Algoritma: {algorithm}")

        n_cases = getattr(model, "n_cases", None)
        if n_cases is not None:
            try:
                parts.append(f"Case: {int(n_cases):,}")
            except (TypeError, ValueError):
                parts.append(f"Case: {n_cases}")

        n_events = getattr(model, "n_events", None)
        if n_events is not None:
            try:
                parts.append(f"Event: {int(n_events):,}")
            except (TypeError, ValueError):
                parts.append(f"Event: {n_events}")

        version = getattr(model, "pm4py_version", None)
        if version:
            parts.append(f"PM4Py: {version}")

        self.meta_label.setText(" · ".join(parts) if parts else "-")

    def set_busy(self, busy: bool) -> None:
        self._busy = bool(busy)
        self.busy_bar.setVisible(self._busy)
        self.busy_label.setVisible(self._busy)
        if self._busy:
            self.busy_label.setText("Menghitung kualitas model...")

    def clear(self) -> None:
        self._report = None
        self._model = None
        self.soundness_badge.setText("N/A")
        self.soundness_badge.setProperty("state", "pending")
        _repolish(self.soundness_badge)
        self.soundness_reason.clear()
        self.soundness_reason.setVisible(False)
        for card in self.metric_cards.values():
            card.set_value("-")
            card.set_subtitle("")
            card.value_label.setProperty("role", "")
            card.set_accent(False)
            _repolish(card.value_label)
        self.meta_label.setText("-")
        self.diagnostics_banner.clear()
        self.set_busy(False)
