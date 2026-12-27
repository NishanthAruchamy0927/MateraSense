from __future__ import annotations

import json
import math

import pytest

from app.ctg_research import (
    CTGIngestionError,
    checksum_bytes,
    detect_discontinuities,
    detect_missing_segments,
    extract_features,
    ingest_maternasense_json,
    ingest_wfdb,
    preprocess_moving_average,
    quality_warnings,
)


def valid_payload() -> dict:
    return {
        "format": "maternasense-ctg-research-json/v1",
        "synthetic": True,
        "record_id": "synthetic-record-01",
        "sampling_hz": 4.0,
        "channels": [
            {"id": "fhr", "name": "FHR", "unit": "bpm", "role": "engineering_signal"},
            {"id": "uc", "name": "UC", "unit": "normalized-index", "role": "engineering_signal"},
        ],
        "samples": [
            {"time_s": 0.0, "values": {"fhr": 140.0, "uc": 10.0}},
            {"time_s": 0.25, "values": {"fhr": 142.0, "uc": 11.0}},
            {"time_s": 0.5, "values": {"fhr": None, "uc": 12.0}},
            {"time_s": 0.75, "values": {"fhr": 146.0, "uc": 13.0}},
        ],
    }


def test_valid_synthetic_json_ingestion():
    raw = json.dumps(valid_payload()).encode("utf-8")
    record = ingest_maternasense_json(raw)
    assert record.record_id == "synthetic-record-01"
    assert record.synthetic is True
    assert record.sampling_hz == 4.0
    assert record.channels[0].id == "fhr"
    assert len(record.samples) == 4
    assert checksum_bytes(raw).startswith("sha256:")


def test_wfdb_format_documented_signature_and_checksum():
    hea = b"synthetic 2 4 4\nsynthetic.dat 16 1 0 -0.0 bpm 16 0 0 FHR\nsynthetic.dat 16 1 0 -0.0 normalized-index 16 0 0 UC\n"
    dat = (140).to_bytes(2, "little", signed=True) + (10).to_bytes(2, "little", signed=True)
    dat += (142).to_bytes(2, "little", signed=True) + (11).to_bytes(2, "little", signed=True)
    dat += (144).to_bytes(2, "little", signed=True) + (12).to_bytes(2, "little", signed=True)
    dat += (146).to_bytes(2, "little", signed=True) + (13).to_bytes(2, "little", signed=True)
    record = ingest_wfdb(hea, {"synthetic.dat": dat}, synthetic=True)
    assert record.sampling_hz == 4.0
    assert [channel.id for channel in record.channels] == ["FHR", "UC"]
    assert len(record.samples) == 4
    assert record.checksum.hexdigest


def test_wfdb_missing_channel_identity_is_rejected():
    hea = b"synthetic 1 4 2\nsynthetic.dat 16 1 0 -0.0 unknown 16 0 0\n"
    dat = (1).to_bytes(2, "little", signed=True) * 2
    with pytest.raises(CTGIngestionError, match="channel identity"):
        ingest_wfdb(hea, {"synthetic.dat": dat}, synthetic=True)


def test_wfdb_truncated_dat_is_rejected():
    hea = b"synthetic 1 4 2\nsynthetic.dat 16 1 0 -0.0 bpm 16 0 0 FHR\n"
    with pytest.raises(CTGIngestionError, match="truncated"):
        ingest_wfdb(hea, {"synthetic.dat": b"\x01\x00"}, synthetic=True)


def test_non_synthetic_json_is_rejected_until_governance():
    payload = valid_payload()
    payload["synthetic"] = False
    with pytest.raises(CTGIngestionError, match="governed"):
        ingest_maternasense_json(json.dumps(payload).encode("utf-8"))


def test_supported_format_only():
    payload = valid_payload()
    payload["format"] = "other-format/v1"
    with pytest.raises(CTGIngestionError, match="format"):
        ingest_maternasense_json(json.dumps(payload).encode("utf-8"))


def test_malformed_json_is_rejected():
    with pytest.raises(CTGIngestionError, match="JSON"):
        ingest_maternasense_json(b"{not json")


def test_duplicate_channel_ids_are_rejected():
    payload = valid_payload()
    payload["channels"][1]["id"] = "fhr"
    with pytest.raises(CTGIngestionError, match="channel"):
        ingest_maternasense_json(json.dumps(payload).encode("utf-8"))


def test_unknown_channel_value_is_rejected():
    payload = valid_payload()
    payload["samples"][0]["values"]["unknown"] = 1.0
    with pytest.raises(CTGIngestionError, match="unknown channel"):
        ingest_maternasense_json(json.dumps(payload).encode("utf-8"))


def test_invalid_sampling_frequency_is_rejected():
    payload = valid_payload()
    payload["sampling_hz"] = 0
    with pytest.raises(CTGIngestionError, match="sampling"):
        ingest_maternasense_json(json.dumps(payload).encode("utf-8"))


def test_non_monotonic_timestamp_is_rejected():
    payload = valid_payload()
    payload["samples"][2]["time_s"] = 0.25
    with pytest.raises(CTGIngestionError, match="monotonic"):
        ingest_maternasense_json(json.dumps(payload).encode("utf-8"))


def test_nan_value_is_rejected():
    payload = valid_payload()
    payload["samples"][0]["values"]["fhr"] = math.nan
    with pytest.raises(CTGIngestionError, match="finite"):
        ingest_maternasense_json(json.dumps(payload).encode("utf-8"))


def test_missing_segments_are_explicit():
    record = ingest_maternasense_json(json.dumps(valid_payload()).encode("utf-8"))
    segments = detect_missing_segments(record, "fhr")
    assert segments == [{"channel_id": "fhr", "start_s": 0.5, "end_s": 0.5, "sample_count": 1}]


def test_discontinuities_use_only_explicit_threshold():
    record = ingest_maternasense_json(json.dumps(valid_payload()).encode("utf-8"))
    found = detect_discontinuities(record, "fhr", max_step=3.0)
    assert found == [{"channel_id": "fhr", "at_s": 0.75, "step": 4.0}]


def test_moving_average_preserves_missing_values_and_records_provenance():
    record = ingest_maternasense_json(json.dumps(valid_payload()).encode("utf-8"))
    result = preprocess_moving_average(record, window_samples=3)
    fhr = result.processed_channels["fhr"]
    assert fhr[2] is None
    assert fhr[0] == 141.0
    assert result.provenance[0]["method"] == "moving_average"
    assert result.provenance[0]["window_samples"] == 3
    assert result.provenance[0]["missing_values_interpolated"] is False


def test_known_answer_features():
    record = ingest_maternasense_json(json.dumps(valid_payload()).encode("utf-8"))
    features = extract_features(record, fhr_discontinuity_step=3.0)
    fhr = features["channels"]["fhr"]
    assert fhr["count"] == 3
    assert fhr["missing_count"] == 1
    assert fhr["missing_fraction"] == 0.25
    assert fhr["mean"] == pytest.approx(142.66666666666666)
    assert fhr["minimum"] == 140.0
    assert fhr["maximum"] == 146.0
    assert fhr["discontinuity_count"] == 1


def test_standard_wfdb_header_is_parsed_without_guessing():
    hea = (
        b"synthetic 2 4 8\n"
        b"synthetic.dat 16 1 0 0 1.0 0.0 bpm 16 0 0 0 0 FHR\n"
        b"synthetic.dat 16 1 0 0 1.0 0.0 normalized-index 16 0 0 0 0 UC\n"
    )
    dat = b"".join((value).to_bytes(2, "little", signed=True) for value in (140, 10, 142, 11, 144, 12, 146, 13, 148, 14, 150, 15, 152, 16, 154, 17))
    record = ingest_wfdb(hea, {"synthetic.dat": dat}, synthetic=True)
    assert record.sampling_hz == 4.0
    assert [channel.unit for channel in record.channels] == ["bpm", "normalized-index"]
    assert [channel.id for channel in record.channels] == ["FHR", "UC"]
    assert len(record.samples) == 8


def test_unsupported_wfdb_format_is_rejected():
    hea = b"synthetic 1 4 2\nsynthetic.dat 212 1 0 -0.0 bpm 16 0 0 0 0 FHR\n"
    dat = b"\x01\x00\x02\x00"
    with pytest.raises(CTGIngestionError, match="Unsupported WFDB format"):
        ingest_wfdb(hea, {"synthetic.dat": dat}, synthetic=True)


def test_standard_header_missing_description_is_rejected():
    hea = b"synthetic 1 4 2\nsynthetic.dat 16 1 0 2.0 bpm 16 0 0 0 0\n"
    dat = b"\x01\x00\x02\x00"
    with pytest.raises(CTGIngestionError, match="channel identity"):
        ingest_wfdb(hea, {"synthetic.dat": dat}, synthetic=True)


def test_moving_average_odd_window_boundaries():
    record = ingest_maternasense_json(json.dumps(valid_payload()).encode("utf-8"))
    one = preprocess_moving_average(record, 1)
    assert one.processed_channels["fhr"] == (140.0, 142.0, None, 146.0)
    with pytest.raises(CTGIngestionError, match="odd"):
        preprocess_moving_average(record, 2)


def test_checksum_is_reproducible_and_distinguishes_bytes():
    raw = json.dumps(valid_payload(), sort_keys=True).encode("utf-8")
    record_a = ingest_maternasense_json(raw)
    record_b = ingest_maternasense_json(raw)
    assert record_a.checksum == record_b.checksum
    assert str(record_a.checksum).startswith("sha256:")
    altered = raw + b" "
    record_c = ingest_maternasense_json(altered)
    assert record_c.checksum != record_a.checksum


def test_quality_warnings_include_missing_segment():
    record = ingest_maternasense_json(json.dumps(valid_payload()).encode("utf-8"))
    warnings = quality_warnings(record, "fhr")
    assert warnings == [{"channel_id":"fhr","type":"missing_segment","start_s":0.5,"end_s":0.5,"sample_count":1}]


def test_empty_signal_is_rejected():
    payload = valid_payload()
    payload["samples"] = []
    with pytest.raises(CTGIngestionError, match="samples"):
        ingest_maternasense_json(json.dumps(payload).encode("utf-8"))


def test_truncated_json_is_rejected():
    with pytest.raises(CTGIngestionError, match="JSON"):
        ingest_maternasense_json(b'{"format":"maternasense-ctg-research-json/v1"')


def test_unsupported_json_unit_is_rejected():
    payload = valid_payload()
    payload["channels"][0]["unit"] = "millivolt"
    with pytest.raises(CTGIngestionError, match="Unsupported unit"):
        ingest_maternasense_json(json.dumps(payload).encode("utf-8"))


def test_sampling_metadata_must_match_timestamp_spacing():
    payload = valid_payload()
    payload["samples"][2]["time_s"] = 0.6
    with pytest.raises(CTGIngestionError, match="sampling_hz"):
        ingest_maternasense_json(json.dumps(payload).encode("utf-8"))


def test_feature_output_has_deterministic_stage59_configuration():
    record = ingest_maternasense_json(json.dumps(valid_payload()).encode("utf-8"))
    features_a = extract_features(record, fhr_discontinuity_step=3.0)
    features_b = extract_features(record, fhr_discontinuity_step=3.0)
    assert features_a == features_b
    assert features_a["feature_version"] == "stage59a-engineering-features-v2"
    assert features_a["sample_count"] == 4
    assert features_a["duration_s"] == 0.75
    assert features_a["extraction_config"] == {
        "missing_values": "preserved",
        "discontinuity_step": 3.0,
        "variance_convention": "population",
        "moving_average": "not_applied",
    }


def test_wfdb_rejects_non_finite_sampling_metadata():
    hea = b"synthetic 1 nan 2\nsynthetic.dat 16 1 0 -0.0 bpm 16 0 0 FHR\n"
    with pytest.raises(CTGIngestionError, match="sampling frequency"):
        ingest_wfdb(hea, {"synthetic.dat": b"\x01\x00\x02\x00"}, synthetic=True)


def test_wfdb_rejects_unsupported_channel_unit():
    hea = b"synthetic 1 4 2\nsynthetic.dat 16 1 0 -0.0 millivolt 16 0 0 FHR\n"
    with pytest.raises(CTGIngestionError, match="Unsupported unit"):
        ingest_wfdb(hea, {"synthetic.dat": b"\x01\x00\x02\x00"}, synthetic=True)
