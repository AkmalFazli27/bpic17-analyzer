import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

try:
    from PySide6.QtWidgets import QApplication

    from bpic17.gui.main_window import MainWindow
    from bpic17.gui.style import apply_to_app
except ImportError as exc:
    print("PySide6 belum terpasang. Jalankan: pip install -r requirements.txt")
    raise SystemExit(1) from exc


def main() -> int:
    app = QApplication(sys.argv)
    apply_to_app(app)
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
