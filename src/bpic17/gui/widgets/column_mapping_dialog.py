from __future__ import annotations

from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from bpic17.core.log_schema import ColumnMapping


class ColumnMappingDialog(QDialog):
    def __init__(
        self,
        columns: tuple[str, ...],
        mapping: ColumnMapping,
        message: str,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Pemetaan Kolom XES")
        self.setMinimumWidth(460)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(12)

        description = QLabel(message, self)
        description.setWordWrap(True)
        layout.addWidget(description)

        form = QFormLayout()
        form.setSpacing(10)
        self._fields: list[QComboBox] = []
        for label, (_, source) in zip(("Case ID", "Aktivitas", "Timestamp"), mapping.items()):
            combo = QComboBox(self)
            combo.setPlaceholderText("Pilih kolom")
            combo.addItems(columns)
            combo.setCurrentIndex(combo.findText(source))
            combo.currentIndexChanged.connect(self._check_selection)
            self._fields.append(combo)
            form.addRow(label, combo)
        layout.addLayout(form)

        note = QLabel(
            "Catatan: 3 kolom di atas adalah kolom wajib process mining. "
            "Atribut lain (seperti org:resource atau lifecycle:transition) tetap dimuat otomatis. "
            "Jika sudah sesuai, klik Batal.",
            self,
        )
        note.setObjectName("captionText")
        note.setWordWrap(True)
        layout.addWidget(note)

        self._error = QLabel(self)
        self._error.setProperty("role", "danger")
        self._error.setWordWrap(True)
        layout.addWidget(self._error)
        self._buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel,
            parent=self,
        )
        self._buttons.button(QDialogButtonBox.StandardButton.Ok).setText("Terapkan")
        self._buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Batal")
        self._buttons.accepted.connect(self.accept)
        self._buttons.rejected.connect(self.reject)
        layout.addWidget(self._buttons)
        self._check_selection()

    @property
    def mapping(self) -> ColumnMapping:
        case_id, activity, timestamp = (combo.currentText() for combo in self._fields)
        return ColumnMapping(case_id=case_id, activity=activity, timestamp=timestamp)

    def _check_selection(self) -> None:
        selected = [combo.currentIndex() for combo in self._fields]
        complete = -1 not in selected
        distinct = len(set(selected)) == len(selected)
        self._error.setText("Pilih tiga kolom yang berbeda." if complete and not distinct else "")
        self._buttons.button(QDialogButtonBox.StandardButton.Ok).setEnabled(complete and distinct)
