from datetime import datetime, timedelta

from openpyxl import load_workbook

from patello_accel.excel_writer import HEADERS, save_samples
from patello_accel.models import Sample


def test_save_samples(tmp_path):
    t0 = datetime(2026, 1, 1, 12, 0, 0)
    samples = [Sample(t0 + timedelta(seconds=i * 0.1), 5 + i * 0.1, 0.4, -1.2, -9.5, 9.6)
               for i in range(5)]
    path = save_samples(tmp_path / "out.xlsx", samples, "COM3", 115200)

    wb = load_workbook(path)
    rows = list(wb["Dados"].values)
    assert list(rows[0]) == HEADERS
    assert len(rows) == 6
    assert rows[1][1] == 0  # tempo relativo ao início da gravação
    assert rows[1][2:] == (0.4, -1.2, -9.5, 9.6)
    info = dict(wb["Info"].values)
    assert info["Porta"] == "COM3" and info["Amostras"] == 5
