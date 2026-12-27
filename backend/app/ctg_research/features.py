from __future__ import annotations

import math
import statistics
from typing import Any, Dict

from .contracts import CTGDocument, CTGIngestionError
from .quality import detect_discontinuities


def extract_features(record: CTGDocument, fhr_discontinuity_step: float | None = None) -> Dict[str, Any]:
    """Extract only mathematical engineering summaries; no clinical interpretation."""
    channel_features: Dict[str, Any] = {}
    for channel in record.channels:
        values = [sample.values.get(channel.id) for sample in record.samples]
        present = [value for value in values if value is not None]
        missing_count = len(values) - len(present)
        if present:
            mean = statistics.fmean(present)
            median = statistics.median(present)
            minimum = min(present)
            maximum = max(present)
            variance = statistics.pvariance(present)
            stddev = math.sqrt(variance)
            rms = math.sqrt(statistics.fmean(value * value for value in present))
        else:
            mean = median = minimum = maximum = variance = stddev = rms = None
        discontinuities = []
        if fhr_discontinuity_step is not None:
            discontinuities = detect_discontinuities(record, channel.id, fhr_discontinuity_step)
        channel_features[channel.id] = {
            "channel_id": channel.id,
            "unit": channel.unit,
            "count": len(present),
            "missing_count": missing_count,
            "missing_fraction": missing_count / len(values),
            "mean": mean,
            "median": median,
            "minimum": minimum,
            "maximum": maximum,
            "variance_convention": "population",
            "population_variance": variance,
            "population_stddev": stddev,
            "rms": rms,
            "discontinuity_count": len(discontinuities),
            "discontinuities": discontinuities,
            "clinical_interpretation": False,
        }

    duration_s = 0.0 if len(record.samples) < 2 else record.samples[-1].time_s - record.samples[0].time_s
    return {
        "format_version": "stage59a-engineering-features-v2",
        "feature_version": "stage59a-engineering-features-v2",
        "record_id": record.record_id,
        "synthetic": record.synthetic,
        "sampling_hz": record.sampling_hz,
        "sample_count": len(record.samples),
        "duration_s": duration_s,
        "extraction_config": {
            "missing_values": "preserved",
            "discontinuity_step": fhr_discontinuity_step,
            "variance_convention": "population",
            "moving_average": "not_applied",
        },
        "channels": channel_features,
        "clinical_interpretation": False,
    }
