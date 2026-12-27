# Stage50A — CTG Signal Research Architecture

## Isolation boundary

The implementation is under `backend/app/ctg_research/` and `frontend/src/research/ctgVisualization.ts`. It is not imported by clinical application startup, patient models, alert services, handover, sync or upload routes.

The isolated frontend route `/ctg-research` is clearly labeled research-only. It has no patient linkage and does not write clinical records.

## Input contracts

### JSON v1

Required fields:

- `format`: exact `maternasense-ctg-research-json/v1`;
- `synthetic`: exactly `true`;
- `record_id` non-empty;
- `sampling_hz` finite and positive;
- `channels`: non-empty list of `id`, `name`, `unit`, `role=engineering_signal`;
- `samples`: non-empty list of `time_s`, `values`.

Values may be finite numbers or `null`. Unknown channel values and duplicate timestamps are rejected.

### WFDB format-16 subset

Required:

- UTF-8 `.hea` text;
- record channel count and positive sampling frequency;
- sample count;
- one signal line per channel;
- only WFDB format 16;
- positive gain and known signal identity;
- supported identities FHR or UC;
- complete `.dat` file lengths;
- little-endian signed 16-bit samples.

The parser does not guess missing channel names, units or sampling frequency.

## Metadata contract

Every `CTGDocument` records:

- format and record ID;
- synthetic/governed designation;
- channel ID/name/unit/role;
- sampling frequency;
- time axis;
- raw checksum;
- source kind and file inventory;
- explicit missing values.

## Raw versus processed

The document preserves raw samples. Preprocessing returns a separate processed-channel map and provenance tuple. It never mutates or interpolates the raw samples.

## Processing provenance

Moving average v1 records:

- method;
- version;
- window size;
- alignment;
- missing interpolation flag;
- raw-preserved flag.

## Error and warning contract

Malformed/ambiguous input raises `CTGIngestionError` with a structured category in the message. Missing segments and discontinuities are represented explicitly in quality outputs. No clinical alert or patient write is produced.

## Visualization

The isolated React page:

- shows original versus moving-average lines;
- distinguishes missing values;
- shows channel metadata, sampling frequency, duration and engineering features;
- loads only JSON contract input;
- rejects non-synthetic input;
- is clearly marked `RESEARCH ONLY — NOT FOR CLINICAL DECISION-MAKING`.
