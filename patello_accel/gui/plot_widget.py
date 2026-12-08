"""Gráfico em tempo real dos eixos X, Y, Z (e magnitude opcional)."""
from collections import deque

import pyqtgraph as pg
from PySide6.QtWidgets import QVBoxLayout, QWidget

SERIES = {
    "X": "#e74c3c",
    "Y": "#27ae60",
    "Z": "#2980b9",
    "Magnitude": "#7f8c8d",
}


class AccelPlot(QWidget):
    def __init__(self, window_seconds: float = 10.0, parent=None):
        super().__init__(parent)
        self.window_seconds = window_seconds
        self._t = deque()
        self._data = {name: deque() for name in SERIES}

        pg.setConfigOptions(antialias=True)
        self.plot = pg.PlotWidget(background="w")
        self.plot.showGrid(x=True, y=True, alpha=0.3)
        self.plot.setLabel("left", "Aceleração", units="m/s²")
        self.plot.setLabel("bottom", "Tempo", units="s")
        self.plot.addLegend(offset=(10, 10))

        self.curves = {
            name: self.plot.plot(name=name, pen=pg.mkPen(color, width=2))
            for name, color in SERIES.items()
        }
        self.set_series_visible("Magnitude", False)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.plot)

    def set_series_visible(self, name: str, visible: bool) -> None:
        self.curves[name].setVisible(visible)

    def set_window(self, seconds: float) -> None:
        self.window_seconds = seconds
        self._trim()
        self.refresh()

    def clear(self) -> None:
        self._t.clear()
        for d in self._data.values():
            d.clear()
        self.refresh()

    def add_samples(self, samples) -> None:
        for s in samples:
            self._t.append(s.elapsed)
            self._data["X"].append(s.x)
            self._data["Y"].append(s.y)
            self._data["Z"].append(s.z)
            self._data["Magnitude"].append(s.magnitude)
        self._trim()

    def refresh(self) -> None:
        t = list(self._t)
        for name, curve in self.curves.items():
            curve.setData(t, list(self._data[name]))
        if t:
            self.plot.setXRange(max(0.0, t[-1] - self.window_seconds), t[-1], padding=0)

    def _trim(self) -> None:
        if not self._t:
            return
        limit = self._t[-1] - self.window_seconds
        while self._t and self._t[0] < limit:
            self._t.popleft()
            for d in self._data.values():
                d.popleft()
