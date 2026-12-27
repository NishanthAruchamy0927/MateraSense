"""Upload validation and image-capture quality checks for CTG image uploads.

IMPORTANT SCOPE NOTE
--------------------
Nothing here interprets a CTG. There is no automated FHR/contraction extraction and no
classification. The "image quality" checks below are generic engineering heuristics about the
*uploaded image file* (is it a real image, is it blank, is the resolution plausible for a CTG
scan). They are NOT a validated CTG signal-quality index and have no clinical meaning.
"""
from __future__ import annotations

import io
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

from PIL import Image, ImageFilter, ImageStat, UnidentifiedImageError

ALLOWED_FORMATS = {
    "png": ("image/png", ".png"),
    "jpeg": ("image/jpeg", ".jpg"),
    "webp": ("image/webp", ".webp"),
    "svg": ("image/svg+xml", ".svg"),
}

_SAFE_STORED_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,120}$")
_SVG_FORBIDDEN = re.compile(
    rb"<\s*script|javascript\s*:|<\s*foreignObject|<\s*iframe|<\s*embed|<\s*object|"
    rb"<!ENTITY|<!DOCTYPE|\son[a-z]+\s*=|data\s*:\s*text/html|"
    rb"(?:xlink:)?href\s*=\s*[\"']\s*(?:https?:|//|file:)",
    re.IGNORECASE,
)
MAX_PIXELS = 40_000_000  # decompression-bomb guard


class UploadRejected(ValueError):
    """Raised for unsupported, malformed or unsafe uploads. Message is safe to show to users."""


@dataclass
class SniffedUpload:
    fmt: str
    content_type: str
    extension: str


def sniff_format(raw: bytes) -> Optional[str]:
    if raw.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if raw.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    if raw[:4] == b"RIFF" and raw[8:12] == b"WEBP":
        return "webp"
    head = raw[:2048].lstrip(b"\xef\xbb\xbf \t\r\n")
    if head.startswith(b"<?xml") or head.lower().startswith(b"<svg"):
        if b"<svg" in raw[:8192].lower():
            return "svg"
    return None


def validate_svg(raw: bytes) -> None:
    if _SVG_FORBIDDEN.search(raw):
        raise UploadRejected(
            "SVG rejected: it contains scripting, external references, entities or embedded objects."
        )
    try:
        root = ET.fromstring(raw)
    except ET.ParseError:
        raise UploadRejected("SVG rejected: file is not well-formed XML.")
    tag = root.tag.rsplit("}", 1)[-1].lower()
    if tag != "svg":
        raise UploadRejected("SVG rejected: root element is not <svg>.")


def validate_upload(raw: bytes) -> SniffedUpload:
    if not raw:
        raise UploadRejected("Uploaded file is empty.")
    fmt = sniff_format(raw)
    if fmt is None:
        raise UploadRejected(
            "Unsupported or unrecognised file. Supported image formats: PNG, JPEG, WebP, SVG. "
            "(The file content was inspected; the file name and declared type are not trusted.)"
        )
    if fmt == "svg":
        validate_svg(raw)
    else:
        try:
            Image.MAX_IMAGE_PIXELS = MAX_PIXELS
            with Image.open(io.BytesIO(raw)) as im:
                im.verify()
            with Image.open(io.BytesIO(raw)) as im:
                im.load()
        except (UnidentifiedImageError, OSError, SyntaxError, Image.DecompressionBombError, ValueError):
            raise UploadRejected("Image rejected: the file is malformed or corrupted.")
    content_type, ext = ALLOWED_FORMATS[fmt]
    return SniffedUpload(fmt=fmt, content_type=content_type, extension=ext)


def safe_stored_path(upload_dir: Path, stored_filename: str) -> Path:
    """Resolve a stored filename inside ``upload_dir`` or raise (path-traversal guard)."""
    if not _SAFE_STORED_NAME.match(stored_filename or "") or ".." in stored_filename:
        raise UploadRejected("Invalid stored file name.")
    base = upload_dir.resolve()
    candidate = (base / stored_filename).resolve()
    if candidate.parent != base:
        raise UploadRejected("Invalid stored file path.")
    return candidate


def assess_image_quality(raw: bytes, fmt: str) -> Dict[str, Any]:
    """Generic image-capture heuristics. Returns a transparent list of checks, not a score."""
    disclaimer = (
        "Generic image-file checks using engineering defaults. This is not a CTG signal-quality "
        "index, is not clinically validated, and does not interpret the trace."
    )
    if fmt == "svg":
        return {
            "assessed": False,
            "reason": "Vector (SVG) file - raster quality checks are not applicable.",
            "checks": [],
            "disclaimer": disclaimer,
        }
    with Image.open(io.BytesIO(raw)) as im:
        width, height = im.size
        gray = im.convert("L")
    stat = ImageStat.Stat(gray)
    mean = float(stat.mean[0])
    std = float(stat.stddev[0])
    edges = gray.filter(ImageFilter.FIND_EDGES)
    edge_mean = float(ImageStat.Stat(edges).mean[0])
    hist = gray.histogram()
    total = sum(hist) or 1
    near_white = sum(hist[240:]) / total
    near_black = sum(hist[:16]) / total

    checks: List[Dict[str, Any]] = []

    def add(key: str, label: str, ok: bool, value: Any, note: str) -> None:
        checks.append({"key": key, "label": label, "status": "pass" if ok else "warn", "value": value, "note": note})

    add("resolution", "Resolution", width >= 600 and height >= 200, f"{width}x{height} px",
        "Very small images may not preserve trace detail (heuristic minimum 600x200 px).")
    add("contrast", "Contrast", std >= 12.0, round(std, 1),
        "Low contrast can indicate a faded or washed-out capture (heuristic: luminance std-dev >= 12).")
    add("not_blank", "Not blank or uniform", edge_mean >= 0.3 and std >= 3.0, round(edge_mean, 2),
        "Almost no edges suggests an empty or uniform image.")
    add("exposure", "Exposure", near_white < 0.995 and near_black < 0.9, f"{near_white:.1%} bright / {near_black:.1%} dark",
        "Nearly all-white or all-black images are likely blank or over/under-exposed.")
    return {
        "assessed": True,
        "width": width,
        "height": height,
        "mean_luminance": round(mean, 1),
        "luminance_stddev": round(std, 1),
        "checks": checks,
        "passed": sum(1 for c in checks if c["status"] == "pass"),
        "total": len(checks),
        "disclaimer": disclaimer,
    }
