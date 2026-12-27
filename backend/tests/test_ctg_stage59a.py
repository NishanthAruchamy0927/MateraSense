from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from app.ctg_research import CTGIngestionError, extract_features, ingest_maternasense_json, ingest_wfdb


PROJECT_ROOT = Path(__file__).resolve().parents[2]
FIXTURE_ROOT = PROJECT_ROOT / "research" / "stage59a_evidence" / "synthetic_benchmark" / "fixtures"


def test_stage59a_valid_json_fixture_is_deterministic_and_has_known_features():
    raw = (FIXTURE_ROOT / "valid_4hz_missing.json").read_bytes()
    record_a = ingest_maternasense_json(raw)
    record_b = ingest_maternasense_json(raw)

    assert record_a.synthetic is True
    assert record_a.checksum == record_b.checksum
    assert len(record_a.samples) == 4
    assert record_a.sampling_hz == 4.0

    features_a = extract_features(record_a, fhr_discontinuity_step=3.0)
    features_b = extract_features(record_a, fhr_discontinuity_step=3.0)
    assert features_a == features_b
    fhr = features_a["channels"]["fhr"]
    assert fhr["count"] == 3
    assert fhr["missing_count"] == 1
    assert fhr["missing_fraction"] == 0.25
    assert fhr["mean"] == pytest.approx(142.66666666666666)
    assert fhr["median"] == 142.0
    assert fhr["population_variance"] == pytest.approx(6.222222222222222)
    assert fhr["rms"] == pytest.approx((140.0**2 + 142.0**2 + 146.0**2) ** 0.5 / (3.0**0.5))
    assert fhr["discontinuity_count"] == 1


def test_stage59a_valid_wfdb_fixture_has_source_integrity_hashes():
    fixture_dir = FIXTURE_ROOT / "wfdb_valid"
    hea = (fixture_dir / "synthetic.hea").read_bytes()
    dat = (fixture_dir / "synthetic.dat").read_bytes()

    record = ingest_wfdb(hea, {"synthetic.dat": dat}, synthetic=True)
    assert record.synthetic is True
    assert record.sampling_hz == 4.0
    assert len(record.samples) == 4
    assert record.source["header_sha256"] == hashlib.sha256(hea).hexdigest()
    assert record.source["dat_sha256"]["synthetic.dat"] == hashlib.sha256(dat).hexdigest()


def test_stage59a_rejection_fixtures_are_all_safe_and_meaningful():
    invalid_unit = (FIXTURE_ROOT / "invalid_unit.json").read_bytes()
    missing_metadata = (FIXTURE_ROOT / "missing_metadata.json").read_bytes()
    corrupted = (FIXTURE_ROOT / "corrupted.json").read_bytes()

    with pytest.raises(CTGIngestionError, match="Unsupported unit"):
        ingest_maternasense_json(invalid_unit)
    with pytest.raises(CTGIngestionError, match="channel name"):
        ingest_maternasense_json(missing_metadata)
    with pytest.raises(CTGIngestionError, match="JSON"):
        ingest_maternasense_json(corrupted)


def test_stage59a_truncated_wfdb_fixture_is_rejected():
    fixture_dir = FIXTURE_ROOT / "wfdb_valid"
    hea = (fixture_dir / "synthetic.hea").read_bytes()
    truncated = (fixture_dir / "truncated.dat").read_bytes()
    with pytest.raises(CTGIngestionError, match="truncated"):
        ingest_wfdb(hea, {"synthetic.dat": truncated}, synthetic=True)


def test_stage59a_fixture_manifest_is_not_treated_as_real_data():
    valid = json.loads((FIXTURE_ROOT / "valid_4hz_missing.json").read_text(encoding="utf-8"))
    assert valid["synthetic"] is True
    assert valid["record_id"].startswith("stage59a-synthetic-")
