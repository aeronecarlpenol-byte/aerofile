"""
AEROFILE Tests — Universal Merge Engine
Tests all enabled format handlers, validation, ordering, error handling,
and end-to-end API merge-to-download workflows.
"""
import csv
import io
import pytest
from PIL import Image
from pypdf import PdfReader, PdfWriter

from app.config import settings
from app.engines.merge import MergeEngine, MergeFileItem, MergeOptions


def _make_pdf_bytes(text_marker: str = "Page", pages: int = 1, encrypt_pw: str | None = None) -> bytes:
    """Create a valid PDF in memory using pypdf (and optional encryption)."""
    writer = PdfWriter()
    for _ in range(pages):
        writer.add_blank_page(width=612, height=792)
    writer.add_metadata({"/Title": text_marker})
    if encrypt_pw:
        writer.encrypt(encrypt_pw)
    buf = io.BytesIO()
    writer.write(buf)
    return buf.getvalue()


def _make_image_bytes(fmt: str = "PNG", color=(30, 80, 160), size=(120, 80)) -> bytes:
    img = Image.new("RGB", size, color)
    buf = io.BytesIO()
    img.save(buf, fmt)
    return buf.getvalue()


def _upload(client, files):
    r = client.post("/api/upload", files=files)
    assert r.status_code == 200, r.text
    data = r.json()
    return data["session_id"], data["files"]


def test_max_upload_limit_is_2gb():
    assert settings.MAX_FILE_SIZE == 2 * 1024 * 1024 * 1024


def test_capabilities_endpoint(client):
    r = client.get("/api/merge/capabilities")
    assert r.status_code == 200
    data = r.json()
    enabled = set(data["enabled_formats"])
    # All locally functional formats must be advertised
    assert {"pdf", "png", "jpg", "jpeg", "webp", "bmp", "tiff", "txt", "rtf", "csv"} <= enabled


def test_merge_two_and_multiple_pdfs_reordered(client):
    pdf1 = _make_pdf_bytes("First", pages=1)
    pdf2 = _make_pdf_bytes("Second", pages=2)
    pdf3 = _make_pdf_bytes("Third", pages=1)

    sid, metas = _upload(client, [
        ("files", ("a.pdf", io.BytesIO(pdf1), "application/pdf")),
        ("files", ("b.pdf", io.BytesIO(pdf2), "application/pdf")),
        ("files", ("c.pdf", io.BytesIO(pdf3), "application/pdf")),
    ])
    # Reorder: c, b, a
    order = [metas[2]["file_id"], metas[1]["file_id"], metas[0]["file_id"]]
    r = client.post("/api/merge", json={
        "session_id": sid,
        "file_order": order,
        "output_format": "pdf",
        "options": {"preserve_bookmarks": True, "preserve_metadata": True},
    })
    assert r.status_code == 200, r.text
    res = r.json()
    assert res["page_count"] == 4
    assert res["output_format"] == "pdf"

    dl = client.get(res["download_url"])
    assert dl.status_code == 200
    reader = PdfReader(io.BytesIO(dl.content))
    assert len(reader.pages) == 4


def test_merge_images_to_pdf_and_tiff(client):
    png = _make_image_bytes("PNG", (200, 40, 40), (160, 100))
    jpg = _make_image_bytes("JPEG", (40, 200, 40), (100, 160))
    webp = _make_image_bytes("WEBP", (40, 40, 200), (120, 120))

    sid, metas = _upload(client, [
        ("files", ("one.png", io.BytesIO(png), "image/png")),
        ("files", ("two.jpg", io.BytesIO(jpg), "image/jpeg")),
        ("files", ("three.webp", io.BytesIO(webp), "image/webp")),
    ])
    fids = [m["file_id"] for m in metas]

    # Image -> multipage PDF
    r_pdf = client.post("/api/merge", json={
        "session_id": sid,
        "file_order": fids,
        "output_format": "pdf",
        "options": {"image_quality": 90, "image_sizing": "fit_a4"},
    })
    assert r_pdf.status_code == 200, r_pdf.text
    dl_pdf = client.get(r_pdf.json()["download_url"])
    assert len(PdfReader(io.BytesIO(dl_pdf.content)).pages) == 3

    # Image -> multipage TIFF
    r_tiff = client.post("/api/merge", json={
        "session_id": sid,
        "file_order": fids,
        "output_format": "tiff",
    })
    assert r_tiff.status_code == 200, r_tiff.text
    dl_tiff = client.get(r_tiff.json()["download_url"])
    with Image.open(io.BytesIO(dl_tiff.content)) as tiff_img:
        assert getattr(tiff_img, "n_frames", 1) == 3


def test_merge_txt_preserving_order(client):
    sid, metas = _upload(client, [
        ("files", ("first.txt", io.BytesIO(b"Alpha line"), "text/plain")),
        ("files", ("second.txt", io.BytesIO(b"Beta line"), "text/plain")),
    ])
    # Reverse order
    r = client.post("/api/merge", json={
        "session_id": sid,
        "file_order": [metas[1]["file_id"], metas[0]["file_id"]],
        "output_format": "txt",
        "options": {"add_section_breaks": True},
    })
    assert r.status_code == 200, r.text
    dl = client.get(r.json()["download_url"])
    text = dl.content.decode("utf-8")
    assert text.index("Beta line") < text.index("Alpha line")


def test_merge_rtf(client):
    rtf1 = b"{\\rtf1\\ansi{\\fonttbl\\f0 Arial;}\\f0 Hello RTF One\\par}"
    rtf2 = b"{\\rtf1\\ansi{\\fonttbl\\f0 Arial;}\\f0 Hello RTF Two\\par}"
    sid, metas = _upload(client, [
        ("files", ("doc1.rtf", io.BytesIO(rtf1), "text/rtf")),
        ("files", ("doc2.rtf", io.BytesIO(rtf2), "text/rtf")),
    ])
    r = client.post("/api/merge", json={
        "session_id": sid,
        "file_order": [m["file_id"] for m in metas],
        "output_format": "rtf",
    })
    assert r.status_code == 200, r.text
    dl = client.get(r.json()["download_url"])
    merged = dl.content.decode("utf-8")
    assert merged.startswith("{\\rtf1")
    assert "Hello RTF One" in merged and "Hello RTF Two" in merged


def test_merge_csv_and_incompatible_columns(client):
    csv1 = b"id,name,score\n1,Alice,95\n"
    csv2 = b"id,name,score\n2,Bob,88\n"
    csv_bad = b"id,email\n3,charlie@example.com\n"

    sid, metas = _upload(client, [
        ("files", ("a.csv", io.BytesIO(csv1), "text/csv")),
        ("files", ("b.csv", io.BytesIO(csv2), "text/csv")),
        ("files", ("bad.csv", io.BytesIO(csv_bad), "text/csv")),
    ])

    # Compatible CSV merge
    r_ok = client.post("/api/merge", json={
        "session_id": sid,
        "file_order": [metas[0]["file_id"], metas[1]["file_id"]],
        "output_format": "csv",
    })
    assert r_ok.status_code == 200, r_ok.text
    dl = client.get(r_ok.json()["download_url"])
    rows = list(csv.reader(io.StringIO(dl.content.decode("utf-8"))))
    assert rows == [["id", "name", "score"], ["1", "Alice", "95"], ["2", "Bob", "88"]]

    # Incompatible CSV columns rejected cleanly
    r_bad = client.post("/api/merge", json={
        "session_id": sid,
        "file_order": [metas[0]["file_id"], metas[2]["file_id"]],
        "output_format": "csv",
    })
    assert r_bad.status_code == 422


def test_validation_duplicates_corrupted_empty_encrypted(tmp_path):
    engine = MergeEngine()

    # Duplicate detection
    p1 = tmp_path / "dup1.txt"
    p2 = tmp_path / "dup2.txt"
    p1.write_text("identical content", encoding="utf-8")
    p2.write_text("identical content", encoding="utf-8")
    report, _ = engine.validate_files([
        MergeFileItem("1", p1, "dup1.txt", "txt", p1.stat().st_size),
        MergeFileItem("2", p2, "dup2.txt", "txt", p2.stat().st_size),
    ], MergeOptions(output_format="txt"))
    assert report.valid is True
    assert "dup2.txt" in report.duplicates

    # Empty file rejected
    empty = tmp_path / "empty.txt"
    empty.write_bytes(b"")
    rep_empty, _ = engine.validate_files([
        MergeFileItem("3", empty, "empty.txt", "txt", 0),
    ], MergeOptions(output_format="txt"))
    assert rep_empty.valid is False
    assert any("empty" in e.lower() for e in rep_empty.errors)

    # Corrupted PDF rejected
    bad_pdf = tmp_path / "corrupt.pdf"
    bad_pdf.write_bytes(b"%PDF-1.4\nnot-actually-valid-pdf-xref")
    rep_corrupt, _ = engine.validate_files([
        MergeFileItem("4", bad_pdf, "corrupt.pdf", "pdf", bad_pdf.stat().st_size),
    ], MergeOptions(output_format="pdf"))
    assert rep_corrupt.valid is False

    # Encrypted PDF rejected
    enc_pdf = tmp_path / "secret.pdf"
    enc_pdf.write_bytes(_make_pdf_bytes(encrypt_pw="pass123"))
    rep_enc, _ = engine.validate_files([
        MergeFileItem("5", enc_pdf, "secret.pdf", "pdf", enc_pdf.stat().st_size),
    ], MergeOptions(output_format="pdf"))
    assert rep_enc.valid is False
    assert any("encrypted" in e.lower() or "password" in e.lower() for e in rep_enc.errors)


def test_unsupported_format_upload_rejected(client):
    r = client.post("/api/upload", files=[
        ("files", ("malware.exe", io.BytesIO(b"MZ\x90\x00"), "application/octet-stream"))
    ])
    assert r.status_code == 422


def test_incompatible_types_grouped_in_validate_endpoint(client):
    pdf = _make_pdf_bytes("Doc")
    csv_bytes = b"col1,col2\n1,2\n"
    sid, metas = _upload(client, [
        ("files", ("doc.pdf", io.BytesIO(pdf), "application/pdf")),
        ("files", ("data.csv", io.BytesIO(csv_bytes), "text/csv")),
    ])
    r = client.post("/api/merge/validate", json={
        "session_id": sid,
        "file_order": [m["file_id"] for m in metas],
        "output_format": "pdf",
    })
    assert r.status_code == 200
    data = r.json()
    assert data["valid"] is False
    assert len(data["groups"]) == 2
