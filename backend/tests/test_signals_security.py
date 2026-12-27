import io
import struct
import zlib
from pathlib import Path

from PIL import Image, ImageDraw

from app.core.config import settings
from app.services.signal_service import UploadRejected, safe_stored_path
from conftest import make_patient
import pytest


def _png(w=800, h=300, draw_lines=True) -> bytes:
    im = Image.new("RGB", (w, h), "white")
    if draw_lines:
        d = ImageDraw.Draw(im)
        for x in range(0, w, 40):
            d.line([(x, 0), (x, h)], fill=(200, 200, 200))
        d.line([(0, 120), (w, 90)], fill="black", width=2)
    buf = io.BytesIO()
    im.save(buf, "PNG")
    return buf.getvalue()


def _upload(client, name, data, ctype, patient_id=None):
    return client.post("/api/v1/signals/upload", data={"patient_id": patient_id} if patient_id else {},
                       files={"file": (name, data, ctype)})


def test_valid_png_is_accepted_with_transparent_quality_checks(api_client):
    p = make_patient(api_client)
    res = _upload(api_client, "trace.png", _png(), "image/png", p["id"])
    assert res.status_code == 201, res.text
    sig = res.json()
    q = sig["extracted_values"]["image_quality"]
    assert q["assessed"] is True and q["total"] == 4
    assert "not a ctg signal-quality index" in q["disclaimer"].lower()
    assert sig["extracted_values"]["extraction_algorithm_implemented"] is False
    assert sig["signal_quality_score"] is None  # no invented score


def test_blank_image_is_flagged_by_quality_checks(api_client):
    sig = _upload(api_client, "blank.png", _png(draw_lines=False), "image/png").json()
    statuses = {c["key"]: c["status"] for c in sig["extracted_values"]["image_quality"]["checks"]}
    assert statuses["not_blank"] == "warn" and statuses["contrast"] == "warn"


def test_tiny_image_flags_resolution(api_client):
    sig = _upload(api_client, "tiny.png", _png(100, 40), "image/png").json()
    assert {c["key"]: c["status"] for c in sig["extracted_values"]["image_quality"]["checks"]}["resolution"] == "warn"


def test_text_file_renamed_png_is_rejected_by_content_not_by_name(api_client):
    res = _upload(api_client, "evil.png", b"this is not an image at all", "image/png")
    assert res.status_code == 400 and "unsupported" in res.json()["detail"].lower()


def test_truncated_png_is_rejected_as_malformed(api_client):
    res = _upload(api_client, "broken.png", _png()[:80], "image/png")
    assert res.status_code == 400


def test_empty_file_rejected(api_client):
    assert _upload(api_client, "e.png", b"", "image/png").status_code == 400


def test_declared_mime_is_not_trusted(api_client):
    # A real PNG with a lying content-type is still stored as a PNG
    res = _upload(api_client, "x.bin", _png(), "text/html")
    assert res.status_code == 201 and res.json()["content_type"] == "image/png"
    assert res.json()["stored_filename"].endswith(".png")


@pytest.mark.parametrize("payload", [
    b"<svg xmlns='http://www.w3.org/2000/svg'><script>alert(1)</script></svg>",
    b"<svg xmlns='http://www.w3.org/2000/svg' onload='alert(1)'></svg>",
    b"<svg xmlns='http://www.w3.org/2000/svg'><foreignObject><div/></foreignObject></svg>",
    b"<!DOCTYPE svg [<!ENTITY x 'y'>]><svg xmlns='http://www.w3.org/2000/svg'>&x;</svg>",
    b"<svg xmlns='http://www.w3.org/2000/svg' xmlns:xlink='http://www.w3.org/1999/xlink'><image xlink:href='http://evil.example/x.png'/></svg>",
    b"<svg xmlns='http://www.w3.org/2000/svg'><a href='javascript:alert(1)'><rect/></a></svg>",
    b"<svg xmlns='http://www.w3.org/2000/svg'><unclosed></svg>",
])
def test_dangerous_or_malformed_svg_is_rejected(api_client, payload):
    assert _upload(api_client, "x.svg", payload, "image/svg+xml").status_code == 400


def test_safe_svg_accepted_and_served_with_restrictive_headers(api_client):
    svg = b"<svg xmlns='http://www.w3.org/2000/svg' width='100' height='50'><rect width='10' height='10'/></svg>"
    sig = _upload(api_client, "ok.svg", svg, "image/svg+xml").json()
    assert sig["extracted_values"]["image_quality"]["assessed"] is False
    img = api_client.get(sig["image_url"].replace("/api/v1", "/api/v1"))
    assert img.status_code == 200
    assert img.headers["content-type"].startswith("image/svg+xml")
    assert img.headers["x-content-type-options"] == "nosniff"
    assert "default-src 'none'" in img.headers["content-security-policy"]
    assert "sandbox" in img.headers["content-security-policy"]


def test_client_filename_cannot_influence_stored_path(api_client):
    res = _upload(api_client, "../../../../etc/passwd.png", _png(), "image/png")
    assert res.status_code == 201
    sig = res.json()
    assert "/" not in sig["stored_filename"] and ".." not in sig["stored_filename"]
    assert "/" not in sig["original_filename"] and "\\" not in sig["original_filename"]
    stored = Path(settings.UPLOAD_DIR) / sig["stored_filename"]
    assert stored.resolve().parent == Path(settings.UPLOAD_DIR).resolve()


@pytest.mark.parametrize("name", ["../x.png", "..\\x.png", "/etc/passwd", "a/b.png", "", ".hidden", "x" * 300])
def test_safe_stored_path_blocks_traversal(name):
    with pytest.raises(UploadRejected):
        safe_stored_path(Path(settings.UPLOAD_DIR), name)


def test_oversized_upload_rejected_with_413(api_client, monkeypatch):
    monkeypatch.setattr(settings, "MAX_UPLOAD_BYTES", 1000)
    assert _upload(api_client, "big.png", _png(), "image/png").status_code == 413


def test_upload_for_unknown_patient_404(api_client):
    assert _upload(api_client, "t.png", _png(), "image/png", "missing-id").status_code == 404


def test_manual_annotation_roundtrip_is_labelled_manual(api_client):
    sig = _upload(api_client, "t.png", _png(), "image/png").json()
    res = api_client.patch(f"/api/v1/signals/{sig['id']}/manual", json={"baseline_fhr": 140, "manual_notes": "n", "corrected_by": "RN-A"})
    assert res.status_code == 200
    body = res.json()
    assert body["extraction_status"] == "manually_annotated"
    assert body["extracted_values"]["manually_verified_by"] == "RN-A"
    assert "image_quality" in body["extracted_values"]  # annotation does not discard the quality record
    assert "no automated" in body["status_message"].lower()
    assert api_client.patch(f"/api/v1/signals/{sig['id']}/manual", json={"baseline_fhr": 5}).status_code == 422
