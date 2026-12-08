from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class Sample:
    """Uma leitura do acelerômetro (m/s²)."""

    timestamp: datetime  # momento de recepção no PC
    elapsed: float       # segundos desde o início da conexão
    x: float
    y: float
    z: float
    magnitude: float
