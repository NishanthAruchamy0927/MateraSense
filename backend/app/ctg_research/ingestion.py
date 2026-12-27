from __future__ import annotations

import hashlib
import json
import math
import struct
from typing import Iterable, Mapping, Optional

from .contracts import (
    CTGChannel,
    CTGChecksum,
    CTGDocument,
    CTGIngestionError,
    CTGSample,
)


JSON_FORMAT = "maternasense-ctg-research-json/v1"
WFDB_FORMAT_VERSION = "wfdb-16bit-header-v1"
SUPPORTED_ENGINEERING_UNITS = {
    "FHR": frozenset(("bpm", "engineering-bpm")),
    "UC": frozenset(("normalized-index",)),
}


def checksum_bytes(raw: bytes) -> CTGChecksum:
    return CTGChecksum("sha256", hashlib.sha256(raw).hexdigest())


def _finite_number(value: object, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise CTGIngestionError(f"{label} must be a finite number")
    result = float(value)
    if not math.isfinite(result):
        raise CTGIngestionError(f"{label} must be finite")
    return result


def _validate_engineering_unit(channel_id: str, unit: str) -> None:
    identity = channel_id.upper()
    allowed = SUPPORTED_ENGINEERING_UNITS.get(identity)
    if allowed is None:
        raise CTGIngestionError(f"Unsupported CTG channel identity: {channel_id}")
    if unit not in allowed:
        raise CTGIngestionError(f"Unsupported unit for {identity}: {unit}")


def ingest_maternasense_json(raw: bytes) -> CTGDocument:
    try:
        payload = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise CTGIngestionError("Malformed CTG JSON") from exc
    if not isinstance(payload, dict):
        raise CTGIngestionError("CTG JSON root must be an object")
    if payload.get("format") != JSON_FORMAT:
        raise CTGIngestionError("Unsupported CTG JSON format")
    if payload.get("synthetic") is not True:
        raise CTGIngestionError("Only explicitly synthetic Stage50A JSON is accepted until governed data access is approved")

    record_id = payload.get("record_id")
    if not isinstance(record_id, str) or not record_id.strip():
        raise CTGIngestionError("record_id is required")
    sampling_hz = _finite_number(payload.get("sampling_hz"), "sampling_hz")
    if sampling_hz <= 0:
        raise CTGIngestionError("sampling_hz must be positive")

    raw_channels = payload.get("channels")
    if not isinstance(raw_channels, list) or not raw_channels:
        raise CTGIngestionError("channels must be a non-empty list")
    channels: list[CTGChannel] = []
    channel_ids: set[str] = set()
    for item in raw_channels:
        if not isinstance(item, dict):
            raise CTGIngestionError("Invalid channel metadata")
        channel_id = item.get("id")
        name = item.get("name")
        unit = item.get("unit")
        role = item.get("role")
        if not isinstance(channel_id, str) or not channel_id.strip():
            raise CTGIngestionError("channel id is required")
        if channel_id in channel_ids:
            raise CTGIngestionError("Duplicate channel id")
        if not isinstance(name, str) or not name.strip():
            raise CTGIngestionError("channel name is required")
        if not isinstance(unit, str) or not unit.strip():
            raise CTGIngestionError("channel unit is required")
        _validate_engineering_unit(channel_id, unit)
        if role != "engineering_signal":
            raise CTGIngestionError("channel role must be engineering_signal")
        channel_ids.add(channel_id)
        channels.append(CTGChannel(channel_id, name, unit, role))

    raw_samples = payload.get("samples")
    if not isinstance(raw_samples, list) or not raw_samples:
        raise CTGIngestionError("samples must be a non-empty list")
    samples: list[CTGSample] = []
    previous_time: Optional[float] = None
    expected_step_s = 1.0 / sampling_hz
    for index, item in enumerate(raw_samples):
        if not isinstance(item, dict):
            raise CTGIngestionError("Invalid sample")
        time_s = _finite_number(item.get("time_s"), f"samples[{index}].time_s")
        if previous_time is None:
            if abs(time_s) > 1e-9:
                raise CTGIngestionError("Time-axis must begin at 0 seconds")
        else:
            if time_s <= previous_time:
                raise CTGIngestionError("Time-axis monotonicity is required")
            observed_step = time_s - previous_time
            tolerance = 1e-9 * max(1.0, abs(observed_step), abs(expected_step_s))
            if abs(observed_step - expected_step_s) > tolerance:
                raise CTGIngestionError("Time-axis spacing is inconsistent with sampling_hz")
        previous_time = time_s
        raw_values = item.get("values")
        if not isinstance(raw_values, dict):
            raise CTGIngestionError("sample values must be an object")
        unknown = set(raw_values) - channel_ids
        if unknown:
            raise CTGIngestionError(f"sample contains unknown channel: {sorted(unknown)[0]}")
        values: dict[str, Optional[float]] = {}
        for channel in channels:
            value = raw_values.get(channel.id)
            if value is None:
                values[channel.id] = None
            else:
                values[channel.id] = _finite_number(value, f"samples[{index}] channel {channel.id}")
        samples.append(CTGSample(time_s=time_s, values=values))

    return CTGDocument(
        format=JSON_FORMAT,
        record_id=record_id,
        synthetic=True,
        sampling_hz=sampling_hz,
        channels=tuple(channels),
        samples=tuple(samples),
        checksum=checksum_bytes(raw),
        source={"kind": "maternasense-ctg-research-json", "raw_size_bytes": len(raw)},
    )


def _parse_hea(hea_bytes: bytes) -> tuple[str, float, int, list[dict[str, object]]]:
    try:
        text = hea_bytes.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise CTGIngestionError("WFDB header is not UTF-8 text") from exc
    lines = [line.strip() for line in text.splitlines() if line.strip() and not line.startswith("#")]
    if len(lines) < 2:
        raise CTGIngestionError("WFDB header lacks record and signal metadata")
    first = lines[0].split()
    if len(first) < 3:
        raise CTGIngestionError("WFDB header record line is incomplete")
    record_name = first[0]
    try:
        num_channels = int(first[1])
        sampling_hz = float(first[2])
    except ValueError as exc:
        raise CTGIngestionError("WFDB header sampling/channel metadata is invalid") from exc
    if num_channels < 1 or not math.isfinite(sampling_hz) or sampling_hz <= 0:
        raise CTGIngestionError("WFDB channel count or sampling frequency is invalid")
    num_samples = int(first[3]) if len(first) >= 4 else 0

    signal_lines = lines[1:]
    if len(signal_lines) != num_channels:
        raise CTGIngestionError("WFDB channel count does not match signal metadata")
    channels: list[dict[str, object]] = []
    for line in signal_lines:
        parts = line.split()
        if len(parts) < 2:
            raise CTGIngestionError("WFDB signal line is incomplete")
        filename = parts[0]
        format_spec = parts[1]
        try:
            file_format = int(format_spec.split("/")[0])
        except ValueError as exc:
            raise CTGIngestionError("WFDB signal format is invalid") from exc
        if file_format != 16:
            raise CTGIngestionError("Unsupported WFDB format: only format 16 is accepted")
        if len(parts) >= 12:
            # WFDB standard signal line:
            # file format samps-per-frame skew byte-offset gain baseline units adc-res adc-zero checksum blocksize description...
            try:
                gain = float(parts[5])
                baseline = float(parts[6])
            except (ValueError, IndexError) as exc:
                raise CTGIngestionError("WFDB gain/baseline metadata is invalid") from exc
            unit = parts[7] if len(parts) >= 8 else ""
            known_description = next((token for token in ("FHR", "UC") if token in {part.upper() for part in parts}), "")
            description = known_description
        else:
            # Permissive legacy fixture subset used by Stage50A tests only:
            # file format gain baseline unit ... description
            try:
                gain = float(parts[2]) if len(parts) >= 3 else 0.0
                baseline = float(parts[4]) if len(parts) >= 5 else 0.0
            except ValueError as exc:
                raise CTGIngestionError("WFDB gain/baseline metadata is invalid") from exc
            unit = parts[5] if len(parts) >= 6 else ""
            description = next((token for token in ("FHR", "UC") if token in {part.upper() for part in parts}), "")
        name = description.strip()
        if name.upper() not in channel_name_allowed():
            raise CTGIngestionError("WFDB channel identity is ambiguous or unsupported")
        if not unit:
            raise CTGIngestionError("WFDB channel unit is missing")
        if not math.isfinite(gain) or not math.isfinite(baseline):
            raise CTGIngestionError("WFDB gain/baseline metadata must be finite")
        _validate_engineering_unit(name.upper(), unit)
        channels.append({"filename": filename, "format": file_format, "gain": gain, "baseline": baseline, "unit": unit, "name": name.upper()})
    return record_name, sampling_hz, num_samples, channels


def channel_name_allowed() -> tuple[str, str]:
    return ("FHR", "UC")


def _same_dat_file(channels: list[dict[str, object]]) -> bool:
    names = {str(channel["filename"]) for channel in channels}
    return len(names) == 1


def ingest_wfdb(hea_bytes: bytes, dat_files: Mapping[str, bytes], synthetic: bool = True) -> CTGDocument:
    """Ingest a minimal, explicitly documented WFDB 16-bit two-file set.

    This is a conservative parser: format 16, monotonic time, known FHR/UC identities
    and complete dat lengths are required. It does not claim access or license.
    """
    record_name, sampling_hz, num_samples, channels = _parse_hea(hea_bytes)
    if synthetic is not True:
        raise CTGIngestionError("Non-synthetic WFDB input requires separate governed-data approval")

    if num_samples <= 0:
        raise CTGIngestionError("WFDB sample count is missing or invalid")

    physical: list[list[Optional[float]]] = [[] for _ in channels]
    if _same_dat_file(channels):
        filename = str(channels[0]["filename"])
        raw = dat_files.get(filename)
        if raw is None:
            raise CTGIngestionError(f"WFDB data file missing: {filename}")
        expected = num_samples * len(channels) * 2
        if len(raw) < expected:
            raise CTGIngestionError("WFDB dat file is truncated")
        if len(raw) != expected:
            raise CTGIngestionError("WFDB dat file size is inconsistent with header metadata")
        for sample_index in range(num_samples):
            offset = sample_index * len(channels) * 2
            for channel_index, channel in enumerate(channels):
                raw_value = struct.unpack_from("<h", raw, offset + channel_index * 2)[0]
                gain = float(channel["gain"])
                baseline = float(channel["baseline"])
                if gain <= 0:
                    raise CTGIngestionError("WFDB channel gain must be positive")
                value = (raw_value - baseline) / gain
                physical[channel_index].append(value)
    else:
        for channel_index, channel in enumerate(channels):
            filename = str(channel["filename"])
            raw = dat_files.get(filename)
            if raw is None:
                raise CTGIngestionError(f"WFDB data file missing: {filename}")
            expected = num_samples * 2
            if len(raw) < expected:
                raise CTGIngestionError("WFDB dat file is truncated")
            if len(raw) != expected:
                raise CTGIngestionError("WFDB dat file size is inconsistent with header metadata")
            gain = float(channel["gain"])
            baseline = float(channel["baseline"])
            if gain <= 0:
                raise CTGIngestionError("WFDB channel gain must be positive")
            for sample_index in range(num_samples):
                raw_value = struct.unpack_from("<h", raw, sample_index * 2)[0]
                physical[channel_index].append((raw_value - baseline) / gain)

    ctg_channels = tuple(
        CTGChannel(
            id=str(channel["name"]),
            name=str(channel["name"]),
            unit=str(channel["unit"]),
            role="engineering_signal",
        )
        for channel in channels
    )
    samples: list[CTGSample] = []
    previous_time = -1.0
    for sample_index in range(num_samples):
        time_s = sample_index / sampling_hz
        if time_s <= previous_time:
            raise CTGIngestionError("WFDB time-axis monotonicity is invalid")
        previous_time = time_s
        values = {str(channel["name"]): physical[index][sample_index] for index, channel in enumerate(channels)}
        samples.append(CTGSample(time_s=time_s, values=values))

    sorted_dat_names = sorted(dat_files)
    all_raw = hea_bytes + b"".join(dat_files[name] for name in sorted_dat_names)
    return CTGDocument(
        format=WFDB_FORMAT_VERSION,
        record_id=record_name,
        synthetic=True,
        sampling_hz=sampling_hz,
        channels=ctg_channels,
        samples=tuple(samples),
        checksum=checksum_bytes(all_raw),
        source={
            "kind": "wfdb-format-16",
            "record_name": record_name,
            "header_sha256": hashlib.sha256(hea_bytes).hexdigest(),
            "dat_files": sorted_dat_names,
            "dat_sha256": {name: hashlib.sha256(dat_files[name]).hexdigest() for name in sorted_dat_names},
        },
    )
