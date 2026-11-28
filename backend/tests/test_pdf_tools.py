"""
AEROFILE Tests — PDF Tools (rotate, delete, split, compress)
"""
import io
import pytest
from PIL import Image

fitz = pytest.importorskip("fitz", reason="PyMuPDF (fitz) not installed — skipping PDF-tools tests")


def _make_pdf_bytes(pages=3):
    """Create a simple multi-page test PDF."""
    doc = fitz.open()
    for i in range(pages):
        page = doc.new_page(width=595, height=842)
        page.insert_text((50, 50), f"Test Page {i + 1}", fontsize=24)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _upload_pdf(client, pages=3):
    pdf_bytes = _make_pdf_bytes(pages)
    r = client.post(
        "/api/upload",
        files=[("files", ("test.pdf", io.BytesIO(pdf_bytes), "application/pdf"))],
    )
    assert r.status_code == 200, r.text
    data = r.json()
    return data["session_id"], data["files"][0]["file_id"]


def test_rotate_all_pages(client):
    sid, fid = _upload_pdf(client, pages=2)
    r = client.post("/api/pdf/rotate", json={
        "session_id": sid,
        "file_id": fid,
        "pages": [],
        "angle": 90,
    })
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["page_count"] == 2
    # Download and verify rotation
    pdf_bytes = client.get(f"/api/download/{data['job_id']}").content
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    assert doc[0].rotation == 90


def test_delete_one_page(client):
    sid, fid = _upload_pdf(client, pages=4)
    r = client.post("/api/pdf/delete-pages", json={
        "session_id": sid,
        "file_id": fid,
        "pages": [2],  # delete page 2
    })
    assert r.status_code == 200, r.text
    assert r.json()["page_count"] == 3


def test_delete_all_pages_fails(client):
    sid, fid = _upload_pdf(client, pages=2)
    r = client.post("/api/pdf/delete-pages", json={
        "session_id": sid, "file_id": fid, "pages": [1, 2],
    })
    assert r.status_code == 422


def test_split_pdf(client):
    sid, fid = _upload_pdf(client, pages=6)
    r = client.post("/api/pdf/split", json={
        "session_id": sid,
        "file_id": fid,
        "split_at_pages": [3],  # → pages 1-2, 3-6
    })
    assert r.status_code == 200, r.text
    data = r.json()
    assert len(data["parts"]) == 2
    assert data["parts"][0]["page_count"] == 2
    assert data["parts"][1]["page_count"] == 4


def test_compress_pdf(client):
    sid, fid = _upload_pdf(client, pages=2)
    r = client.post("/api/pdf/compress", json={
        "session_id": sid, "file_id": fid, "quality": 60,
    })
    assert r.status_code == 200, r.text
    assert r.json()["size_bytes"] > 0


def test_preview_pdf_page(client):
    sid, fid = _upload_pdf(client, pages=2)
    r = client.get(f"/api/preview/{sid}/{fid}/0")
    assert r.status_code == 200
    assert r.headers["content-type"] == "image/png"
    assert r.content[:4] == b"\x89PNG"


def test_preview_out_of_range(client):
    sid, fid = _upload_pdf(client, pages=1)
    r = client.get(f"/api/preview/{sid}/{fid}/99")
    assert r.status_code == 422
