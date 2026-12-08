"""Leitura da porta serial em uma thread separada.

A thread coloca as amostras em uma fila; a interface drena a fila
periodicamente (QTimer), assim nenhum objeto Qt é tocado fora da thread principal.
"""
import math
import queue
import random
import threading
import time
from datetime import datetime
from typing import List, Optional

import serial
from serial.tools import list_ports

from .models import Sample
from .parser import parse_line

SIMULATOR_PORT = "SIMULADOR"
COMMON_BAUDRATES = [9600, 19200, 38400, 57600, 115200, 230400, 460800, 921600]


def available_ports() -> List[str]:
    ports = [p.device for p in sorted(list_ports.comports(), key=lambda p: p.device)]
    return ports + [SIMULATOR_PORT]


def port_description(device: str) -> str:
    if device == SIMULATOR_PORT:
        return "Dados simulados (sem hardware)"
    for p in list_ports.comports():
        if p.device == device:
            return p.description
    return ""


class SerialReader:
    """Lê linhas da porta, converte em `Sample` e publica em `self.samples`."""

    def __init__(self, port: str, baudrate: int):
        self.port = port
        self.baudrate = baudrate
        self.samples: "queue.Queue[Sample]" = queue.Queue()
        self.errors: "queue.Queue[str]" = queue.Queue()
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._serial: Optional[serial.Serial] = None
        self._t0 = 0.0

    # ------------------------------------------------------------------ API
    def start(self) -> None:
        """Abre a porta (levanta serial.SerialException se falhar) e inicia a thread."""
        if self.port != SIMULATOR_PORT:
            self._serial = serial.Serial(self.port, self.baudrate, timeout=0.2)
            self._serial.reset_input_buffer()
        self._t0 = time.perf_counter()
        self._stop.clear()
        target = self._run_simulator if self.port == SIMULATOR_PORT else self._run_serial
        self._thread = threading.Thread(target=target, name="SerialReader", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=2)
        if self._serial and self._serial.is_open:
            self._serial.close()
        self._thread = None
        self._serial = None

    @property
    def running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    # ------------------------------------------------------------ internals
    def _emit(self, reading) -> None:
        x, y, z, mag = reading
        self.samples.put(
            Sample(datetime.now(), time.perf_counter() - self._t0, x, y, z, mag)
        )

    def _run_serial(self) -> None:
        buffer = b""
        try:
            while not self._stop.is_set():
                chunk = self._serial.read(self._serial.in_waiting or 1)
                if not chunk:
                    continue
                buffer += chunk
                *lines, buffer = buffer.split(b"\n")
                for raw in lines:
                    reading = parse_line(raw.decode("utf-8", errors="ignore"))
                    if reading:
                        self._emit(reading)
        except (serial.SerialException, OSError) as exc:
            self.errors.put(f"Erro na porta {self.port}: {exc}")

    def _run_simulator(self) -> None:
        """Gera ~50 Hz de dados parecidos com o firmware real."""
        while not self._stop.is_set():
            t = time.perf_counter() - self._t0
            x = 0.4 + 2.0 * math.sin(2 * math.pi * 0.5 * t) + random.gauss(0, 0.03)
            y = -1.25 + 1.0 * math.cos(2 * math.pi * 0.3 * t) + random.gauss(0, 0.03)
            z = -9.5 + random.gauss(0, 0.05)
            self._emit((x, y, z, math.sqrt(x * x + y * y + z * z)))
            time.sleep(0.02)
