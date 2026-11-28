"""
AEROFILE Tests — Upload & Session
"""
import io
from PIL import Image


def _png_bytes():
    img = Image.new("RGB", (100, 100), (10, 20, 30))
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue()


def _txt_bytes():
    return b"Hello AEROFILE upload test."


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_root(client):
    r = client.get("/")
    data = r.json()
    assert data["app"] == "AEROFILE"
    assert "creator" in data


def test_upload_png(client):
    png = _png_bytes()
    r = client.post(
        "/api/upload",
        files=[("files", ("test.png", io.BytesIO(png), "image/png"))],
    )
    assert r.status_code == 200
    data = r.json()
    assert "session_id" in data
    assert len(data["files"]) == 1
    assert data["files"][0]["detected_type"] == "png"


def test_upload_txt(client):
    r = client.post(
        "/api/upload",
        files=[("files", ("readme.txt", io.BytesIO(_txt_bytes()), "text/plain"))],
    )
    assert r.status_code == 200
    data = r.json()
    assert data["files"][0]["detected_type"] == "txt"


def test_upload_bad_extension_rejected(client):
    """A .xyz file should be rejected."""
    r = client.post(
        "/api/upload",
        files=[("files", ("bad.xyz", io.BytesIO(b"garbage"), "application/octet-stream"))],
    )
    # Should fail — unsupported format
    assert r.status_code in (415, 422)


def test_session_lifecycle(client):
    png = _png_bytes()
    r = client.post(
        "/api/upload",
        files=[("files", ("img.png", io.BytesIO(png), "image/png"))],
    )
    assert r.status_code == 200
    sid = r.json()["session_id"]

    # Get session
    r2 = client.get(f"/api/session/{sid}")
    assert r2.status_code == 200
    assert r2.json()["session_id"] == sid

    # Delete session
    r3 = client.delete(f"/api/session/{sid}")
    assert r3.status_code == 200

    # Should now be gone
    r4 = client.get(f"/api/session/{sid}")
    assert r4.status_code == 404


def test_multiple_files_same_session(client):
    png = _png_bytes()
    r = client.post(
        "/api/upload",
        files=[
            ("files", ("a.png", io.BytesIO(png), "image/png")),
            ("files", ("b.txt", io.BytesIO(_txt_bytes()), "text/plain")),
        ],
    )
    assert r.status_code == 200
    data = r.json()
    assert len(data["files"]) == 2
