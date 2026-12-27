from __future__ import annotations

import math
from typing import Any, Dict, List, Optional

from .contracts import CTGDocument, CTGIngestionError, CTGProcessedDocument


def detect_missing_segments(record: CTGDocument, channel_id: str) -> list[dict[str, object]]:
    if channel_id not in {channel.id for channel in record.channels}:
        raise CTGIngestionError("Unknown CTG channel")
    segments: list[dict[str, object]] = []
    start: Optional[float] = None
    end: Optional[float] = None
    count = 0
    for sample in record.samples:
        value = sample.values.get(channel_id)
        if value is None:
            if start is None:
                start = sample.time_s
            end = sample.time_s
            count += 1
        elif start is not None:
            segments.append({"channel_id": channel_id, "start_s": start, "end_s": end, "sample_count": count})
            start = None
            end = None
            count = 0
    if start is not None:
        segments.append({"channel_id": channel_id, "start_s": start, "end_s": end, "sample_count": count})
    return segments


def detect_discontinuities(record: CTGDocument, channel_id: str, max_step: float) -> list[dict[str, object]]:
    if channel_id not in {channel.id for channel in record.channels}:
        raise CTGIngestionError("Unknown CTG channel")
    if not math.isfinite(max_step) or max_step <= 0:
        raise CTGIngestionError("max_step must be positive and finite")
    found: list[dict[str, object]] = []
    previous: Optional[float] = None
    for sample in record.samples:
        value = sample.values.get(channel_id)
        if value is None:
            continue
        if previous is not None:
            step = abs(value - previous)
            if step > max_step:
                found.append({"channel_id": channel_id, "at_s": sample.time_s, "step": step})
        previous = value
    return found


def quality_warnings(record: CTGDocument, channel_id: str) -> list[dict[str, object]]:
    """Return explicit engineering quality warnings; never a clinical interpretation."""
    if channel_id not in {channel.id for channel in record.channels}:
        raise CTGIngestionError("Unknown CTG channel")
    missing = detect_missing_segments(record, channel_id)
    warnings: list[dict[str, object]] = []
    for segment in missing:
        warnings.append({"channel_id": channel_id, "type": "missing_segment", **segment})
    if len(record.samples) < 2:
        warnings.append({"channel_id": channel_id, "type": "insufficient_duration", "sample_count": len(record.samples)})
    return warnings


def preprocess_moving_average(record: CTGDocument, window_samples: int) -> CTGProcessedDocument:
    if window_samples < 1:
        raise CTGIngestionError("Moving-average window must be positive")
    if window_samples % 2 == 0:
        raise CTGIngestionError("Moving-average window must be odd for centered alignment")

    radius = window_samples // 2
    processed: Dict[str, tuple[Optional[float], ...]] = {}
    for channel in record.channels:
        output: list[Optional[float]] = []
        for index, sample in enumerate(record.samples):
            value = sample.values.get(channel.id)
            if value is None:
                output.append(None)
                continue
            window: list[float] = []
            for neighbor in record.samples[max(0, index - radius):min(len(record.samples), index + radius + 1)]:
                neighbor_value = neighbor.values.get(channel.id)
                if neighbor_value is not None:
                    window.append(neighbor_value)
            output.append(sum(window) / len(window) if window else None)
        processed[channel.id] = tuple(output)

    provenance: tuple[Dict[str, Any], ...] = (
        {
            "method": "moving_average",
            "version": "stage50a-ma-v1",
            "window_samples": window_samples,
            "alignment": "centered",
            "missing_values_interpolated": False,
            "raw_preserved": True,
        },
    )
    return CTGProcessedDocument(raw=record, processed_channels=processed, provenance=provenance)
