"""Exportação das amostras gravadas para .xlsx."""
from datetime import datetime
from pathlib import Path
from typing import Sequence

from openpyxl import Workbook

from .models import Sample

EXCEL_MAX_DATA_ROWS = 1_048_575  # limite do Excel menos a linha de cabeçalho
HEADERS = ["Data/Hora", "Tempo (s)", "X (m/s²)", "Y (m/s²)", "Z (m/s²)", "Magnitude (m/s²)"]


def default_filename(directory: Path) -> Path:
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    return directory / f"patello_accel_{stamp}.xlsx"


def save_samples(
    path: Path,
    samples: Sequence[Sample],
    port: str = "",
    baudrate: int = 0,
) -> Path:
    """Salva as amostras em `path`. Divide em várias abas se passar do limite do Excel."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    wb = Workbook(write_only=True)
    t_offset = samples[0].elapsed if samples else 0.0

    chunks = [samples[i:i + EXCEL_MAX_DATA_ROWS]
              for i in range(0, len(samples), EXCEL_MAX_DATA_ROWS)] or [[]]
    for idx, chunk in enumerate(chunks, start=1):
        ws = wb.create_sheet("Dados" if len(chunks) == 1 else f"Dados_{idx}")
        ws.append(HEADERS)
        for s in chunk:
            ws.append([
                s.timestamp.strftime("%Y-%m-%d %H:%M:%S.%f")[:-3],
                round(s.elapsed - t_offset, 4),
                s.x, s.y, s.z, s.magnitude,
            ])

    info = wb.create_sheet("Info")
    info.append(["Sensor", "LIS2DH12"])
    info.append(["Porta", port])
    info.append(["Baudrate", baudrate])
    info.append(["Amostras", len(samples)])
    if samples:
        info.append(["Início", samples[0].timestamp.isoformat(sep=" ", timespec="milliseconds")])
        info.append(["Fim", samples[-1].timestamp.isoformat(sep=" ", timespec="milliseconds")])
        duration = samples[-1].elapsed - samples[0].elapsed
        info.append(["Duração (s)", round(duration, 3)])
        if duration > 0:
            info.append(["Taxa média (Hz)", round((len(samples) - 1) / duration, 2)])

    wb.save(path)
    return path
