"""
AEROFILE Tests — Format Conversion
"""
import io
from PIL import Image


def _png_bytes():
    img = Image.new("RGB", (150, 100), (40, 80, 160))
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue()


def _txt_bytes():
    return b"AEROFILE conversion test file.\nThis tests txt-to-pdf conversion.\n" * 10


def _upload(client, files):
    r = client.post("/api/upload", files=files)
    assert r.status_code == 200, r.text
    data = r.json()
    return data["session_id"], data["files"][0]["file_id"]


def test_png_to_pdf(client):
    sid, fid = _upload(client, [
        ("files", ("img.png", io.BytesIO(_png_bytes()), "image/png"))
    ])
    r = client.post("/api/convert", json={
        "session_id": sid, "file_id": fid,
        "output_format": "pdf", "quality": 85,
    })
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["output_format"] == "pdf"
    assert data["page_count"] >= 1

    # Verify download is a valid PDF
    dl = client.get(data["download_url"])
    assert dl.status_code == 200
    assert dl.content[:4] == b"%PDF"


def test_txt_to_pdf(client):
    sid, fid = _upload(client, [
        ("files", ("doc.txt", io.BytesIO(_txt_bytes()), "text/plain"))
    ])
    r = client.post("/api/convert", json={
        "session_id": sid, "file_id": fid,
        "output_format": "pdf", "quality": 85,
    })
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["page_count"] >= 1
    dl = client.get(data["download_url"])
    assert dl.content[:4] == b"%PDF"


def test_pdf_to_png(client):
    """Convert a PDF page to a PNG image."""
    import pytest
    fitz = pytest.importorskip("fitz", reason="PyMuPDF (fitz) not installed")
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((50, 50), "AEROFILE PDF→PNG test", fontsize=20)
    buf = io.BytesIO()
    doc.save(buf)
    pdf_bytes = buf.getvalue()

    sid, fid = _upload(client, [
        ("files", ("doc.pdf", io.BytesIO(pdf_bytes), "application/pdf"))
    ])
    r = client.post("/api/convert", json={
        "session_id": sid, "file_id": fid,
        "output_format": "png", "quality": 90,
    })
    assert r.status_code == 200, r.text
    dl = client.get(r.json()["download_url"])
    assert dl.content[:4] == b"\x89PNG"
