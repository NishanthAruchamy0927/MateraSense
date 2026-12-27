from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


class CTGIngestionError(ValueError):
    """Raised for malformed, ambiguous or unsupported CTG research input."""


@dataclass(frozen=True)
class CTGChannel:
    id: str
    name: str
    unit: str
    role: str


@dataclass(frozen=True)
class CTGSample:
    time_s: float
    values: Dict[str, Optional[float]]


@dataclass(frozen=True)
class CTGChecksum:
    algorithm: str
    hexdigest: str

    def __str__(self) -> str:
        return f"{self.algorithm}:{self.hexdigest}"

    def startswith(self, prefix: str) -> bool:
        return str(self).startswith(prefix)


@dataclass(frozen=True)
class CTGDocument:
    format: str
    record_id: str
    synthetic: bool
    sampling_hz: float
    channels: tuple[CTGChannel, ...]
    samples: tuple[CTGSample, ...]
    checksum: CTGChecksum
    source: Dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class CTGProcessedDocument:
    raw: CTGDocument
    processed_channels: Dict[str, tuple[Optional[float], ...]]
    provenance: tuple[Dict[str, Any], ...]
