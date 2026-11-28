"""
AEROFILE Tests — Merge Service
"""
import io
from PIL import Image


def _png_bytes(color=(30, 60, 120), size=(200, 200)):
    img = Image.new("RGB", size, color)
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue()


def _upload(client, files):
    """Upload files and return (session_id, [file_ids])."""
    r = client.post("/api/upload", files=files)
    assert r.status_code == 200, r.text
    data = r.json()
    return data["session_id"], [f["file_id"] for f in data["files"]]


def test_merge_png_txt(client):
    """Merge a PNG and a TXT into one PDF."""
    png = _png_bytes()
    txt = b"This is a text file for AEROFILE merge test.\nSecond line."
    sid, fids = _upload(client, [
        ("files", ("img.png", io.BytesIO(png), "image/png")),
        ("files", ("doc.txt", io.BytesIO(txt), "text/plain")),
    ])

    r = client.post("/api/merge", json={
        "session_id": sid,
        "file_order": fids,
        "page_operations": [],
        "deleted_pages": [],
        "output_format": "pdf",
    })
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["output_format"] == "pdf"
    assert data["page_count"] >= 2
    assert "job_id" in data
    assert data["download_url"].startswith("/api/download/")


def test_merge_download(client):
    """Merged PDF should be downloadable and valid."""
    png = _png_bytes()
    sid, fids = _upload(client, [
        ("files", ("img.png", io.BytesIO(png), "image/png")),
    ])
    r = client.post("/api/merge", json={
        "session_id": sid,
        "file_order": fids,
        "page_operations": [],
        "deleted_pages": [],
        "output_format": "pdf",
    })
    assert r.status_code == 200
    job_id = r.json()["job_id"]

    dl = client.get(f"/api/download/{job_id}")
    assert dl.status_code == 200
    assert dl.content[:4] == b"%PDF"


def test_merge_empty_session_fails(client):
    """Merge with empty file_order should fail."""
    from app.services.file_service import create_session
    import asyncio
    sid = asyncio.run(create_session()).session_id
    r = client.post("/api/merge", json={
        "session_id": sid,
        "file_order": [],
        "page_operations": [],
        "deleted_pages": [],
        "output_format": "pdf",
    })
    assert r.status_code == 400


def test_merge_multiple_pngs_ordered(client):
    """Three PNGs merged in reverse order."""
    pngs = [
        _png_bytes((255, 0, 0)),
        _png_bytes((0, 255, 0)),
        _png_bytes((0, 0, 255)),
    ]
    files = [
        ("files", (f"img{i}.png", io.BytesIO(p), "image/png"))
        for i, p in enumerate(pngs)
    ]
    sid, fids = _upload(client, files)

    # Merge in reverse order
    r = client.post("/api/merge", json={
        "session_id": sid,
        "file_order": list(reversed(fids)),
        "page_operations": [],
        "deleted_pages": [],
        "output_format": "pdf",
    })
    assert r.status_code == 200
    assert r.json()["page_count"] == 3
