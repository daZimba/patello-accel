"""Interpreta as linhas enviadas pelo firmware.

Formato esperado:
    X: 0.41  Y: -1.24  Z: -9.59  Magnitude: 9.68
Linhas que não seguem o padrão (ex.: "Aceleracao em m/s^2") são ignoradas.
"""
import re
from typing import Optional, Tuple

_NUM = r"([-+]?\d+(?:\.\d+)?)"
_LINE_RE = re.compile(
    rf"X:\s*{_NUM}\s+Y:\s*{_NUM}\s+Z:\s*{_NUM}(?:\s+Magnitude:\s*{_NUM})?",
    re.IGNORECASE,
)

Reading = Tuple[float, float, float, float]


def parse_line(line: str) -> Optional[Reading]:
    """Retorna (x, y, z, magnitude) ou None se a linha não for uma leitura.

    Se a magnitude não vier na linha, ela é calculada.
    """
    match = _LINE_RE.search(line)
    if not match:
        return None
    x, y, z = (float(match.group(i)) for i in (1, 2, 3))
    mag = match.group(4)
    magnitude = float(mag) if mag is not None else (x * x + y * y + z * z) ** 0.5
    return x, y, z, magnitude
