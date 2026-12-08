"""Janela principal: conexão serial, gráfico e gravação em Excel."""
import queue
from pathlib import Path
from typing import List, Optional

import serial
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDoubleSpinBox, QFileDialog, QGridLayout, QGroupBox,
    QHBoxLayout, QLabel, QMainWindow, QMessageBox, QPushButton, QVBoxLayout, QWidget,
)

from ..excel_writer import default_filename, save_samples
from ..models import Sample
from ..serial_reader import COMMON_BAUDRATES, SerialReader, available_ports, port_description
from .plot_widget import AccelPlot

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
UI_REFRESH_MS = 33  # ~30 fps


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Patello Accel – LIS2DH12")
        self.resize(1100, 650)

        self.reader: Optional[SerialReader] = None
        self.recording = False
        self.recorded: List[Sample] = []
        self._rate_count = 0

        self._build_ui()
        self.refresh_ports()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self._poll)
        self.rate_timer = QTimer(self)
        self.rate_timer.timeout.connect(self._update_rate)

    # ------------------------------------------------------------------ UI
    def _build_ui(self) -> None:
        # Conexão
        self.port_combo = QComboBox()
        self.port_combo.setMinimumWidth(140)
        self.port_combo.currentTextChanged.connect(
            lambda p: self.port_combo.setToolTip(port_description(p)))
        self.refresh_btn = QPushButton("Atualizar")
        self.refresh_btn.clicked.connect(self.refresh_ports)

        self.baud_combo = QComboBox()
        self.baud_combo.setEditable(True)  # permite digitar qualquer valor
        self.baud_combo.addItems([str(b) for b in COMMON_BAUDRATES])
        self.baud_combo.setCurrentText("115200")

        self.connect_btn = QPushButton("Conectar")
        self.connect_btn.setCheckable(True)
        self.connect_btn.clicked.connect(self.toggle_connection)

        conn = QGroupBox("Conexão")
        cl = QHBoxLayout(conn)
        cl.addWidget(QLabel("Porta:"))
        cl.addWidget(self.port_combo)
        cl.addWidget(self.refresh_btn)
        cl.addSpacing(12)
        cl.addWidget(QLabel("Baudrate:"))
        cl.addWidget(self.baud_combo)
        cl.addSpacing(12)
        cl.addWidget(self.connect_btn)
        cl.addStretch()

        # Gravação
        self.record_btn = QPushButton("Iniciar gravação")
        self.record_btn.setEnabled(False)
        self.record_btn.clicked.connect(self.toggle_recording)
        self.record_label = QLabel("Amostras gravadas: 0")

        rec = QGroupBox("Gravação (Excel)")
        rl = QHBoxLayout(rec)
        rl.addWidget(self.record_btn)
        rl.addWidget(self.record_label)
        rl.addStretch()

        top = QHBoxLayout()
        top.addWidget(conn, 3)
        top.addWidget(rec, 2)

        # Gráfico
        self.plot = AccelPlot(window_seconds=10.0)

        # Painel lateral: valores atuais e opções de exibição
        self.value_labels = {}
        values = QGroupBox("Leitura atual (m/s²)")
        vl = QGridLayout(values)
        for row, name in enumerate(["X", "Y", "Z", "Magnitude"]):
            vl.addWidget(QLabel(f"{name}:"), row, 0)
            lbl = QLabel("—")
            lbl.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            lbl.setStyleSheet("font: bold 14pt 'Consolas';")
            vl.addWidget(lbl, row, 1)
            self.value_labels[name] = lbl
        self.rate_label = QLabel("Taxa: — Hz")
        vl.addWidget(self.rate_label, 4, 0, 1, 2)

        view = QGroupBox("Exibição")
        gl = QVBoxLayout(view)
        for name in ["X", "Y", "Z", "Magnitude"]:
            cb = QCheckBox(name)
            cb.setChecked(name != "Magnitude")
            cb.toggled.connect(lambda on, n=name: self.plot.set_series_visible(n, on))
            gl.addWidget(cb)
        win_row = QHBoxLayout()
        win_row.addWidget(QLabel("Janela (s):"))
        self.window_spin = QDoubleSpinBox()
        self.window_spin.setRange(1, 300)
        self.window_spin.setValue(10)
        self.window_spin.valueChanged.connect(self.plot.set_window)
        win_row.addWidget(self.window_spin)
        gl.addLayout(win_row)
        clear_btn = QPushButton("Limpar gráfico")
        clear_btn.clicked.connect(self.plot.clear)
        gl.addWidget(clear_btn)

        side = QVBoxLayout()
        side.addWidget(values)
        side.addWidget(view)
        side.addStretch()

        middle = QHBoxLayout()
        middle.addWidget(self.plot, 1)
        middle.addLayout(side)

        root = QWidget()
        layout = QVBoxLayout(root)
        layout.addLayout(top)
        layout.addLayout(middle, 1)
        self.setCentralWidget(root)
        self.statusBar().showMessage("Desconectado")

    # ------------------------------------------------------------ conexão
    def refresh_ports(self) -> None:
        current = self.port_combo.currentText()
        self.port_combo.clear()
        self.port_combo.addItems(available_ports())
        if current:
            self.port_combo.setCurrentText(current)

    def toggle_connection(self, checked: bool) -> None:
        if checked:
            self.connect_serial()
        else:
            self.disconnect_serial()

    def connect_serial(self) -> None:
        port = self.port_combo.currentText()
        try:
            baud = int(self.baud_combo.currentText())
            if baud <= 0:
                raise ValueError
        except ValueError:
            QMessageBox.warning(self, "Baudrate inválido", "Informe um baudrate numérico positivo.")
            self.connect_btn.setChecked(False)
            return

        reader = SerialReader(port, baud)
        try:
            reader.start()
        except (serial.SerialException, OSError) as exc:
            QMessageBox.critical(self, "Erro de conexão", f"Não foi possível abrir {port}:\n{exc}")
            self.connect_btn.setChecked(False)
            return

        self.reader = reader
        self.plot.clear()
        self._set_connected_ui(True)
        self.statusBar().showMessage(f"Conectado em {port} @ {baud} baud")
        self.timer.start(UI_REFRESH_MS)
        self.rate_timer.start(1000)

    def disconnect_serial(self) -> None:
        if self.recording:
            self.stop_recording()
        self.timer.stop()
        self.rate_timer.stop()
        if self.reader:
            self.reader.stop()
            self.reader = None
        self._set_connected_ui(False)
        self.rate_label.setText("Taxa: — Hz")
        self.statusBar().showMessage("Desconectado")

    def _set_connected_ui(self, connected: bool) -> None:
        self.connect_btn.setChecked(connected)
        self.connect_btn.setText("Desconectar" if connected else "Conectar")
        for w in (self.port_combo, self.baud_combo, self.refresh_btn):
            w.setEnabled(not connected)
        self.record_btn.setEnabled(connected)

    # ------------------------------------------------------------ dados
    def _poll(self) -> None:
        if not self.reader:
            return
        batch: List[Sample] = []
        try:
            while True:
                batch.append(self.reader.samples.get_nowait())
        except queue.Empty:
            pass

        if batch:
            self.plot.add_samples(batch)
            self.plot.refresh()
            last = batch[-1]
            for name, val in zip(("X", "Y", "Z", "Magnitude"),
                                 (last.x, last.y, last.z, last.magnitude)):
                self.value_labels[name].setText(f"{val:8.2f}")
            self._rate_count += len(batch)
            if self.recording:
                self.recorded.extend(batch)
                self.record_label.setText(f"Amostras gravadas: {len(self.recorded)}")

        try:
            error = self.reader.errors.get_nowait()
        except queue.Empty:
            return
        self.disconnect_serial()
        QMessageBox.critical(self, "Conexão perdida", error)

    def _update_rate(self) -> None:
        self.rate_label.setText(f"Taxa: {self._rate_count} Hz")
        self._rate_count = 0

    # ------------------------------------------------------------ gravação
    def toggle_recording(self) -> None:
        if self.recording:
            self.stop_recording()
        else:
            self.recorded = []
            self.recording = True
            self.record_btn.setText("Parar e salvar")
            self.record_label.setText("Amostras gravadas: 0")

    def stop_recording(self) -> None:
        self.recording = False
        self.record_btn.setText("Iniciar gravação")
        if not self.recorded:
            self.statusBar().showMessage("Gravação vazia: nada a salvar", 5000)
            return

        suggested = default_filename(DATA_DIR)
        path, _ = QFileDialog.getSaveFileName(
            self, "Salvar dados", str(suggested), "Planilha Excel (*.xlsx)")
        if not path:
            answer = QMessageBox.question(
                self, "Descartar gravação?",
                f"{len(self.recorded)} amostras não foram salvas. Descartar?")
            if answer != QMessageBox.Yes:
                return self.stop_recording()
            self.recorded = []
            return

        try:
            saved = save_samples(Path(path), self.recorded,
                                 self.reader.port if self.reader else "",
                                 self.reader.baudrate if self.reader else 0)
        except OSError as exc:
            QMessageBox.critical(self, "Erro ao salvar", str(exc))
            return
        self.statusBar().showMessage(f"{len(self.recorded)} amostras salvas em {saved}", 10000)
        self.recorded = []

    # ------------------------------------------------------------ eventos
    def closeEvent(self, event) -> None:
        self.disconnect_serial()
        super().closeEvent(event)
