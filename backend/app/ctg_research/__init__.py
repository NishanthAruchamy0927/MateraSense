"""Isolated CTG research signal-processing foundation.

This package performs format validation, quality checks and mathematical engineering
features only. It is not clinical monitoring and does not create alerts or predictions.
"""
from .contracts import (
    CTGChannel,
    CTGChecksum,
    CTGDocument,
    CTGIngestionError,
    CTGProcessedDocument,
    CTGSample,
)
from .ingestion import checksum_bytes, ingest_maternasense_json, ingest_wfdb
from .quality import detect_discontinuities, detect_missing_segments, preprocess_moving_average, quality_warnings
from .features import extract_features

__all__ = [
    "CTGChannel",
    "CTGChecksum",
    "CTGDocument",
    "CTGIngestionError",
    "CTGProcessedDocument",
    "CTGSample",
    "checksum_bytes",
    "detect_discontinuities",
    "detect_missing_segments",
    "extract_features",
    "ingest_maternasense_json",
    "ingest_wfdb",
    "preprocess_moving_average",
    "quality_warnings",
]
