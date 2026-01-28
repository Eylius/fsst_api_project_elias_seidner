import sys
from datetime import datetime, timezone
import requests
from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QDoubleSpinBox,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

BASE_URL = "https://api.binance.com"
ENDPOINT = "/api/v3/ticker/price"
SYMBOLS = ["BTCEUR", "SOLEUR", "XRPEUR", "ETHEUR"]


def fetch_price(symbol: str) -> float:
    """Holt den aktuellen Preis eines Symbols von Binance."""
    response = requests.get(BASE_URL + ENDPOINT, params={"symbol": symbol}, timeout=10)
    response.raise_for_status()
    return float(response.json()["price"])


class PricePanel(QWidget):
    """Kleines Panel: Symbol-Auswahl, Preis und Status."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)

        # Anzeige des aktuellen Preises
        self.price_label = QLabel("--")
        self.price_label.setAlignment(Qt.AlignHCenter)
        self.price_label.setFont(QFont("Segoe UI", 26, QFont.Bold))

        # Dropdown fuer das Symbol
        self.symbol_combo = QComboBox()
        self.symbol_combo.addItems(SYMBOLS)

        # Statuszeile fuer Zeitstempel oder Fehler
        self.status_label = QLabel("Bereit")
        self.status_label.setWordWrap(True)

        # Zeile fuer Label + Dropdown
        row = QHBoxLayout()
        row.addWidget(QLabel("Symbol:"))
        row.addWidget(self.symbol_combo)
        row.addStretch()

        # Alles untereinander anordnen
        layout = QVBoxLayout()
        layout.addWidget(self.price_label)
        layout.addLayout(row)
        layout.addWidget(self.status_label)
        self.setLayout(layout)

    def update_price(self, price: float, ts: str, symbol: str) -> None:
        self.price_label.setText(f"{price:,.2f} EUR")
        self.status_label.setText(f"{ts} - {symbol}")

    def show_error(self, message: str) -> None:
        self.status_label.setText(message)


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Binance Live Ticker (einfach)")
        self.resize(1100, 320)

        # Obere Steuerzeile: gemeinsames Intervall und Start/Stop
        top = QHBoxLayout()
        top.addWidget(QLabel("Intervall (alle):"))
        self.interval_spin = QDoubleSpinBox()
        self.interval_spin.setRange(0.2, 30.0)
        self.interval_spin.setSingleStep(0.2)
        self.interval_spin.setValue(1.0)
        self.interval_spin.setSuffix(" s")
        top.addWidget(self.interval_spin)

        self.start_button = QPushButton("Start")
        self.start_button.setCheckable(True)
        self.start_button.toggled.connect(self._toggle)
        top.addWidget(self.start_button)
        top.addStretch()

        # Vier Panels nebeneinander darstellen
        self.panels = [PricePanel(self) for _ in range(4)]
        row = QHBoxLayout()
        for panel in self.panels:
            row.addWidget(panel)

        # Gesamt-Layout zusammenbauen
        container = QWidget()
        outer = QVBoxLayout()
        outer.addLayout(top)
        outer.addLayout(row)
        container.setLayout(outer)
        self.setCentralWidget(container)

        # Timer laesst regelmaessig refresh_all laufen
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh_all)

    def _toggle(self, checked: bool) -> None:
        """Startet oder stoppt den gemeinsamen Timer."""
        interval_ms = int(self.interval_spin.value() * 1000)
        if checked:
            self.timer.start(interval_ms)
            self.start_button.setText("Stop")
            self.refresh_all()
        else:
            self.timer.stop()
            self.start_button.setText("Start")
            for panel in self.panels:
                panel.show_error("Gestoppt")

    def refresh_all(self) -> None:
        """Aktualisiert alle Panels nacheinander."""
        for panel in self.panels:
            symbol = panel.symbol_combo.currentText()
            try:
                price = fetch_price(symbol)
                ts = datetime.now(timezone.utc).strftime("%H:%M:%S UTC")
                panel.update_price(price, ts, symbol)
            except requests.HTTPError as e:
                status = e.response.status_code if e.response else "?"
                panel.show_error(f"HTTP {status}: {e}")
            except requests.RequestException as e:
                panel.show_error(f"Netzwerkfehler: {e}")


def main() -> None:
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
